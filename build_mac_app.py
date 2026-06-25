from __future__ import annotations

import plistlib
import shutil
import stat
from pathlib import Path


APP_NAME = "Backup Integrity"
BUNDLE_ID = "local.backup-integrity.app"
ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
APP_BUNDLE = DIST / f"{APP_NAME}.app"
CONTENTS = APP_BUNDLE / "Contents"
MACOS = CONTENTS / "MacOS"
RESOURCES = CONTENTS / "Resources"
APP_RESOURCES = RESOURCES / "app"


def write_info_plist() -> None:
    info = {
        "CFBundleDevelopmentRegion": "ko",
        "CFBundleDisplayName": APP_NAME,
        "CFBundleExecutable": "BackupIntegrity",
        "CFBundleIdentifier": BUNDLE_ID,
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": APP_NAME,
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "1.0.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "10.13",
        "NSHighResolutionCapable": True,
    }
    with (CONTENTS / "Info.plist").open("wb") as handle:
        plistlib.dump(info, handle)


def write_launcher() -> None:
    launcher = MACOS / "BackupIntegrity"
    launcher.write_text(
        """#!/bin/sh
PATH="/opt/homebrew/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin"
export PATH

DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$DIR/../Resources/app"
LOG_DIR="$HOME/Library/Logs"
LOG_FILE="$LOG_DIR/Backup Integrity.log"
HOST_ARCH="$(/usr/bin/uname -m)"

mkdir -p "$LOG_DIR"
cd "$APP_DIR" || exit 1

python_runtime_arch() {
  "$1" -c 'import platform; print(platform.machine())' 2>/dev/null
}

python_has_tkinter() {
  "$1" -c 'import tkinter' >/dev/null 2>&1
}

python_is_usable() {
  candidate="$1"

  if [ ! -x "$candidate" ]; then
    return 1
  fi

  runtime_arch="$(python_runtime_arch "$candidate")"
  if [ "$HOST_ARCH" = "arm64" ] && [ "$runtime_arch" != "arm64" ]; then
    echo "[$(/bin/date '+%Y-%m-%d %H:%M:%S')] Skipping non-arm64 Python: $candidate ($runtime_arch)" >> "$LOG_FILE"
    return 1
  fi

  if ! python_has_tkinter "$candidate"; then
    echo "[$(/bin/date '+%Y-%m-%d %H:%M:%S')] Skipping Python without tkinter: $candidate" >> "$LOG_FILE"
    return 1
  fi

  return 0
}

PYTHON_BIN=""
for candidate in \
  /opt/homebrew/bin/python3 \
  /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
  /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 \
  /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 \
  /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 \
  /usr/bin/python3
do
  if python_is_usable "$candidate"; then
    PYTHON_BIN="$candidate"
    break
  fi
done

if [ -z "$PYTHON_BIN" ] && command -v python3 >/dev/null 2>&1; then
  candidate="$(command -v python3)"
  if python_is_usable "$candidate"; then
    PYTHON_BIN="$candidate"
  fi
fi

if [ -z "$PYTHON_BIN" ] && python_is_usable /usr/local/bin/python3; then
  PYTHON_BIN="/usr/local/bin/python3"
fi

if [ -z "$PYTHON_BIN" ]; then
  if [ "$HOST_ARCH" = "arm64" ]; then
    /usr/bin/osascript -e 'display dialog "Apple Silicon용 ARM64 Python 3와 tkinter를 찾을 수 없습니다. python.org의 macOS Apple Silicon installer 또는 ARM Homebrew Python을 설치한 뒤 다시 실행하세요." buttons {"확인"} default button "확인" with icon stop'
  else
    /usr/bin/osascript -e 'display dialog "python3와 tkinter를 찾을 수 없습니다. Python 3 설치 후 다시 실행하세요." buttons {"확인"} default button "확인" with icon stop'
  fi
  exit 1
fi

PYTHON_ARCH="$(python_runtime_arch "$PYTHON_BIN")"
echo "[$(/bin/date '+%Y-%m-%d %H:%M:%S')] Starting Backup Integrity with $PYTHON_BIN ($PYTHON_ARCH on $HOST_ARCH)" >> "$LOG_FILE"

if [ "$BACKUP_INTEGRITY_PRINT_PYTHON" = "1" ]; then
  echo "$PYTHON_BIN $PYTHON_ARCH $HOST_ARCH"
  exit 0
fi

"$PYTHON_BIN" backup_integrity_app.py >> "$LOG_FILE" 2>&1
STATUS=$?

if [ "$STATUS" -ne 0 ]; then
  /usr/bin/osascript -e 'display dialog "앱 실행 중 오류가 발생했습니다. 로그 파일을 확인하세요: ~/Library/Logs/Backup Integrity.log" buttons {"확인"} default button "확인" with icon stop'
fi

exit "$STATUS"
""",
        encoding="utf-8",
    )
    launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def copy_app_files() -> None:
    APP_RESOURCES.mkdir(parents=True, exist_ok=True)
    for filename in ("backup_integrity_app.py", "backup_core.py"):
        shutil.copy2(ROOT / filename, APP_RESOURCES / filename)


def build() -> Path:
    if APP_BUNDLE.exists():
        shutil.rmtree(APP_BUNDLE)

    MACOS.mkdir(parents=True, exist_ok=True)
    RESOURCES.mkdir(parents=True, exist_ok=True)
    (CONTENTS / "PkgInfo").write_text("APPL????", encoding="ascii")
    write_info_plist()
    write_launcher()
    copy_app_files()
    return APP_BUNDLE


if __name__ == "__main__":
    bundle = build()
    print(bundle)
