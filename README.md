# 백업 무결성 검증 도구

원본 파일 또는 폴더를 하나 이상의 백업 대상 폴더로 복제하고, 체크섬과 바이트 크기를 비교해 무결성을 검증하는 데스크톱 앱입니다.

## macOS 앱 실행

이미 생성된 앱:

```text
dist/Backup Integrity.app
```

Finder에서 `dist` 폴더를 열고 `Backup Integrity.app`을 더블클릭하면 실행됩니다.

터미널에서 열려면:

```bash
open "dist/Backup Integrity.app"
```

앱 실행 오류 로그:

```text
~/Library/Logs/Backup Integrity.log
```

Apple Silicon 맥에서는 ARM64 Python만 사용합니다. 앱 런처는 `/opt/homebrew/bin/python3`, Python.org 프레임워크 Python, `/usr/bin/python3` 순서로 확인하고, Intel/Rosetta Python은 건너뜁니다.

## Windows 실행

Windows에서는 앱 번들이 아니라 Python 기반 실행 폴더를 사용합니다.

배포 폴더:

```text
dist/BackupIntegrity-Windows
```

배포 ZIP:

```text
dist/BackupIntegrity-Windows.zip
```

Windows에서 `BackupIntegrity-Windows` 폴더를 열고 `run_windows.bat`를 더블클릭하면 실행됩니다.

필요 조건:

- Python 3 for Windows
- 설치 시 `tcl/tk and IDLE` 옵션 활성화

## 다시 빌드

macOS 앱 번들:

```bash
python3 build_mac_app.py
```

Windows 배포 폴더/ZIP:

```bash
python3 build_windows_package.py
```

## GitHub 배포

GitHub에 push하면 Actions의 `Build` 워크플로가 실행됩니다.

- 테스트 실행
- macOS 앱 번들 ZIP 생성
- Windows 실행 패키지 ZIP 생성

빌드 결과는 GitHub Actions 실행 화면의 Artifacts에서 받을 수 있습니다.

## Python으로 직접 실행

```bash
python3 backup_integrity_app.py
```

## 주요 기능

- 원본 파일 또는 폴더 선택
- 백업 대상 폴더 여러 개 추가 및 순차 작업 큐 실행
- 체크섬 모델 선택: MD5, SHA-1, SHA-256, SHA-512, SHA3-256, BLAKE2b, CRC32, xxHash64
- 원본/복사본 바이트 크기 비교
- 최종 검증 조건: 체크섬 일치 + 바이트 크기 일치
- 숨김 파일 표시 및 심볼릭 링크/장치 파일 같은 특수 항목 건너뜀 기록
- 진행률, 현재 파일, 현재 단계, 파일별 결과, 실시간 로그 표시
- 매 대상마다 HTML/JSON/CSV/MHL 스타일 리포트 생성

## 리포트

리포트는 각 백업 대상 폴더의 `_backup_reports` 폴더에 생성됩니다.

- `backup_report_<run_id>.html`
- `backup_report_<run_id>.json`
- `backup_report_<run_id>.csv`
- `backup_report_<run_id>.mhl`

## 테스트

```bash
python3 -m unittest discover -s tests
```
