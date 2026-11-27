"""Upload limits and decoding, with validation delegated to the existing engine."""

import json
from pathlib import Path
import tomllib

import pytest

from churn_utils import DataLoadError, DataValidationError, validate_accounts
from dataset_upload import MAX_UPLOAD_ACCOUNTS, MAX_UPLOAD_BYTES, parse_uploaded_accounts


def record(account_id="upload-01"):
    return {"account_id": account_id, "account_name": "Example", "plan_tier": "Custom",
            "weekly_logins": [10] * 4 + [5] * 4}


def encode(records):
    return json.dumps({"accounts": records}, ensure_ascii=False).encode("utf-8")


def test_valid_utf8_upload_uses_existing_validator(monkeypatch):
    item = record()
    item["account_name"] = "Caf\u00e9 Example"
    payload = encode([item])
    seen = []

    def validate(data):
        seen.append(data)
        return validate_accounts(data)

    monkeypatch.setattr("dataset_upload.validate_accounts", validate)
    assert parse_uploaded_accounts(payload, "usage.JSON") == [item]
    assert seen == [{"accounts": [item]}]


def test_exact_file_size_limit_is_accepted():
    data = encode([record()])
    padded = data + b" " * (MAX_UPLOAD_BYTES - len(data))
    assert len(padded) == MAX_UPLOAD_BYTES
    assert parse_uploaded_accounts(padded, "usage.json") == [record()]


def test_oversize_is_rejected_before_decoding(monkeypatch):
    def unexpected_decode(*args, **kwargs):
        pytest.fail("Oversized data must not be parsed")

    monkeypatch.setattr("dataset_upload.json.loads", unexpected_decode)
    with pytest.raises(DataValidationError, match="5 MB"):
        parse_uploaded_accounts(b" " * (MAX_UPLOAD_BYTES + 1), "usage.json")


def test_record_limit_accepts_exactly_ten_thousand():
    records = [record(f"upload-{index}") for index in range(MAX_UPLOAD_ACCOUNTS)]
    assert len(parse_uploaded_accounts(encode(records), "usage.json")) == MAX_UPLOAD_ACCOUNTS


def test_excess_records_rejected_before_validation(monkeypatch):
    def unexpected_validation(_data):
        pytest.fail("Oversized account lists must not reach schema validation")

    monkeypatch.setattr("dataset_upload.validate_accounts", unexpected_validation)
    with pytest.raises(DataValidationError, match="10,000 account record limit"):
        parse_uploaded_accounts(encode([{}] * (MAX_UPLOAD_ACCOUNTS + 1)), "usage.json")


@pytest.mark.parametrize("filename", ["usage.csv", "usage", "usage.json.exe", ""])
def test_non_json_extensions_rejected(filename):
    with pytest.raises(DataValidationError, match=".json extension"):
        parse_uploaded_accounts(encode([record()]), filename)


@pytest.mark.parametrize("payload,pattern", [
    (b"", "Invalid JSON"),
    (b"{", "line 1, column 2"),
    (b"\xff\xfe", "UTF-8"),
    (b'{"accounts": [], "extra": NaN}', "NaN and Infinity"),
    (b'{"accounts": [], "extra": Infinity}', "NaN and Infinity"),
    (b'{"accounts": [], "extra": -Infinity}', "NaN and Infinity"),
    (b"[" * 10_000 + b"]" * 10_000, "nested too deeply"),
    (b"[1" + b"0" * 5000 + b"]", "numeric value cannot be parsed"),
])
def test_bad_encoding_and_json_have_safe_errors(payload, pattern):
    with pytest.raises(DataLoadError, match=pattern) as caught:
        parse_uploaded_accounts(payload, "private-customer-file.json")
    assert "private-customer-file" not in str(caught.value)


@pytest.mark.parametrize("data", [None, [], {}, {"accounts": []}, {"accounts": [None]}])
def test_wrong_schema_is_rejected_by_engine(data):
    with pytest.raises(DataValidationError):
        parse_uploaded_accounts(json.dumps(data).encode(), "usage.json")


def test_duplicate_ids_and_invalid_old_counts_are_rejected():
    with pytest.raises(DataValidationError, match="duplicate ID"):
        parse_uploaded_accounts(encode([record(), record()]), "usage.json")
    item = record()
    item["weekly_logins"] = [None] + item["weekly_logins"]
    with pytest.raises(DataValidationError, match=r"weekly_logins\[0\]"):
        parse_uploaded_accounts(encode([item]), "usage.json")


def test_parser_performs_no_file_io_or_customer_logging(monkeypatch, caplog):
    def forbidden_open(*args, **kwargs):
        pytest.fail("Upload parsing must not open or write files")

    monkeypatch.setattr("builtins.open", forbidden_open)
    assert parse_uploaded_accounts(encode([record()]), "private-customer-file.json") == [record()]
    assert not caplog.records


def test_streamlit_transport_limit_matches_application_limit():
    root = Path(__file__).resolve().parents[1]
    config = tomllib.loads((root / ".streamlit/config.toml").read_text(encoding="utf-8"))
    assert config["server"]["maxUploadSize"] * 1024 * 1024 == MAX_UPLOAD_BYTES
