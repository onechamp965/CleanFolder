# 운영체제별 배포

각 운영체제에서 Python 가상환경을 만들고 `requirements-build.txt`를 설치합니다. 빌드 도구와 Qt 버전은 해당 파일에 고정합니다. macOS 설치본은 빌드 머신과 같은 CPU 아키텍처로 생성합니다. 설치본의 최소 macOS 버전은 14.2.1이며, 빌드와 검증 단계에서 번들 내 Mach-O 바이너리의 최소 OS 선언이 이 기준을 넘는지 확인합니다.

## macOS

```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python -m scripts.release macos
python -m scripts.verify_macos
```

검증 스크립트는 체크섬 목록에 현재 ZIP과 DMG가 들어 있는지 확인하고, 두 파일에서 각각 복사한 앱을 실행합니다. 화면이 있는 Mac에서는 `python -m scripts.verify_macos --native-gui`로 DMG에서 복사한 앱의 Cocoa 시작을 확인할 수 있습니다.

결과는 `dist/macos/`에 저장됩니다. DMG를 기본 다운로드로 제공하고 ZIP은 대체 다운로드로 제공합니다. 두 파일을 모두 받을 필요는 없습니다.

이전 앱과 용량 비교:

```bash
python -m scripts.release macos --baseline dist/CleanFolder.app
```

기존 `python scripts/build_macos.py` 명령도 지원합니다.

### macOS 14.2.1 실행 문제

v1.6.0 설치 점검에서 Apple Silicon의 macOS 14.2.1에 설치한 앱이 창을 띄우기 전에 종료됐습니다. 터미널에서는 QtCore의 `_os_sync_wait_on_address` 심볼을 못 찾았고, 해당 프레임워크가 macOS 14.4용으로 빌드됐다고 보고했습니다. 기존 패키지는 Python과 Qt wheel 태그를 사용해 `Info.plist`의 최소 OS를 정했기 때문에 실제 번들보다 낮은 버전을 표시했습니다.

초기 점검에서는 PySide6 6.11.3과 6.10.2로 실행됐다고 보고했습니다. 이번 빌드에서 받은 두 wheel은 QtCore 프레임워크와 별개로 Python 바인딩이 macOS 15.0을 요구한다고 선언했습니다. v1.6.1의 macOS 빌드에서는 프레임워크와 Python 바인딩 모두 더 낮은 최소 OS를 선언하는 PySide6 6.9.3으로 고정하고 `LSMinimumSystemVersion`을 14.2.1로 명시했습니다. 실행 파일, Python 확장, Qt 프레임워크와 플러그인 중 더 높은 OS를 요구하는 바이너리가 있으면 DMG와 ZIP 생성 전에 중단합니다. 이 검사는 바이너리 선언을 확인하며, 지원 하한 OS의 실제 실행 검증도 별도로 필요합니다.

v1.6.1 후보는 Apple Silicon·macOS 27.2.1에서 테스트 140개, 번들·DMG 검증, DMG에서 복사한 앱의 Cocoa 시작을 확인했습니다. macOS 14.2.1 실기기에서 이 후보를 다시 실행하는 검증은 남아 있습니다. 로컬 산출물에는 임시 서명을 적용했습니다.

## Windows

Windows PowerShell에서 실행합니다.

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-build.txt
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m scripts.release windows
```

결과는 `dist/windows/`에 저장됩니다. ZIP 전체를 풀고 `CleanFolder/CleanFolder.exe`를 실행합니다. 실행 파일만 따로 옮기면 안 됩니다.

Windows 빌드 경로는 준비되어 있으나, Windows에서 직접 빌드·실행 검증하기 전에는 정식 배포본으로 표시하지 않습니다. 현재 Windows 산출물은 설치 마법사가 아닌 포터블 ZIP을 대상으로 합니다.

## 배포 전 확인

- 테스트 전체 통과, 정리·미리보기·복구·휴지통·설정 실제 조작 확인
- Python이 별도로 설치되지 않은 컴퓨터에서 실행 확인
- 한글 파일 이름·긴 경로·이름 충돌·접근 권한 확인
- 기존 버전의 작업 기록과 설정을 읽고 복구할 수 있는지 확인
- macOS 서명·공증, Windows 코드 서명은 별도 절차로 진행
- 새 버전 설치본은 GitHub Releases, 소스는 저장소에 업로드

각 결과 폴더의 `size-report.json`은 심볼릭 링크 중복을 제외한 실제 파일 바이트 합계입니다. Finder·탐색기의 디스크 할당 용량과는 다를 수 있습니다. `SHA256SUMS.txt`로 배포 파일의 해시를 확인할 수 있습니다.

업로드용 소스 ZIP은 `python -m scripts.source_archive`로 만듭니다. 가상환경·빌드 결과·Git 기록은 포함하지 않으며 ZIP 최상위에 README와 프로젝트 파일이 놓입니다.
