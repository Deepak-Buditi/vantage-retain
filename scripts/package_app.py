"""Build a source-only Azure ZIP from an explicit allowlist; never deploy it."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = (
    "app.py",
    "churn_utils.py",
    "dashboard_view.py",
    "dataset_upload.py",
    "account_usage.json",
    "requirements.txt",
    "assets/dashboard.css",
    ".streamlit/config.toml",
)


def build_package() -> Path:
    for name in RUNTIME_FILES:
        source = ROOT / name
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"Required runtime file is missing or outside the project: {name}")

    destination = ROOT / "dist" / "vantage-retain.zip"
    destination.parent.mkdir(exist_ok=True)
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for name in RUNTIME_FILES:
            archive.write(ROOT / name, arcname=name)

    with ZipFile(destination) as archive:
        if tuple(archive.namelist()) != RUNTIME_FILES or archive.testzip() is not None:
            raise ValueError("Deployment archive validation failed.")
    return destination


if __name__ == "__main__":
    package = build_package()
    print(f"Prepared {package} ({len(RUNTIME_FILES)} runtime files). Nothing was deployed.")
