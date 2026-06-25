from __future__ import annotations

import zipfile
from pathlib import Path
from shutil import copy2, rmtree


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PACKAGE_DIR = DIST / "BackupIntegrity-Windows"
ZIP_PATH = DIST / "BackupIntegrity-Windows.zip"

FILES = [
    "backup_core.py",
    "backup_integrity_app.py",
    "run_windows.bat",
]

README_WINDOWS = """Backup Integrity - Windows

Run:
1. Install Python 3 for Windows from https://www.python.org/downloads/windows/
2. During installation, keep "tcl/tk and IDLE" enabled.
3. Double-click run_windows.bat.

Reports are written to each selected backup folder:
<selected backup folder>\\_backup_reports

Verification passes only when both checks match:
- checksum
- byte size

The app can process multiple destination folders as a sequential queue.
Reports are generated as HTML, JSON, CSV, and MHL-style XML.
Hidden files are copied and marked. Symlinks and special device files are skipped and reported.

Included files:
- backup_integrity_app.py
- backup_core.py
- run_windows.bat
"""


def build() -> tuple[Path, Path]:
    if PACKAGE_DIR.exists():
        rmtree(PACKAGE_DIR)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)

    for filename in FILES:
        copy2(ROOT / filename, PACKAGE_DIR / filename)

    readme_path = PACKAGE_DIR / "README_WINDOWS.txt"
    readme_path.write_text(README_WINDOWS, encoding="utf-8", newline="\r\n")

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(PACKAGE_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(PACKAGE_DIR.parent))

    return PACKAGE_DIR, ZIP_PATH


if __name__ == "__main__":
    package_dir, zip_path = build()
    print(package_dir)
    print(zip_path)
