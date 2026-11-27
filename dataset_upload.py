"""Bounded, in-memory JSON decoding; account validation stays in the engine."""

import json

from churn_utils import Account, DataLoadError, DataValidationError, validate_accounts


MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_UPLOAD_ACCOUNTS = 10_000


def _reject_constant(_value: str) -> None:
    raise DataLoadError("Invalid JSON: NaN and Infinity are not permitted.")


def parse_uploaded_accounts(payload: bytes, filename: str) -> list[Account]:
    """Validate size and format before delegating the complete schema to the engine.

    No files, logs, global data cache, or risk calculations are created here.
    Errors identify locations, never customer values or the uploaded filename.
    """
    if len(payload) > MAX_UPLOAD_BYTES:
        raise DataValidationError("Upload exceeds the 5 MB limit (5,242,880 bytes).")
    if not filename.casefold().endswith(".json"):
        raise DataValidationError("Choose a file with a .json extension.")
    try:
        data = json.loads(payload.decode("utf-8"), parse_constant=_reject_constant)
    except UnicodeDecodeError:
        raise DataLoadError("The uploaded dataset must be UTF-8 encoded JSON.") from None
    except json.JSONDecodeError as error:
        raise DataLoadError(
            f"Invalid JSON at line {error.lineno}, column {error.colno}."
        ) from None
    except DataLoadError:
        raise
    except RecursionError:
        raise DataLoadError("Invalid JSON: the document is nested too deeply.") from None
    except ValueError:
        raise DataLoadError("Invalid JSON: a numeric value cannot be parsed.") from None

    if isinstance(data, dict) and isinstance(data.get("accounts"), list):
        if len(data["accounts"]) > MAX_UPLOAD_ACCOUNTS:
            raise DataValidationError("Upload exceeds the 10,000 account record limit.")
    return validate_accounts(data)
