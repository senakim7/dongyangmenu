# 개발 환경과 검증

## 준비

- 웹·서버: Python 3.11과 `server/requirements.txt`의 의존성
- Android: JDK 17, Android SDK 36, Android Studio 또는 Gradle Wrapper
- 웹 JavaScript 문법 검사: Node.js
- 선택적인 브라우저 테스트: Playwright와 Google Chrome
- Azure Functions 로컬 호스트·배포: Azure Functions Core Tools 4

기본 개발 서버는 Core Tools나 Azure 로그인이 없어도 실행할 수 있습니다.

```sh
python -m pip install -r server/requirements.txt
python server/service.py
```

접속 주소: `http://127.0.0.1:8765/api/app`. 서버는 로컬 루프백에만 바인딩됩니다. 학교 데이터 조회에는 인터넷 연결이 필요합니다.

## 기본 테스트

```sh
python -m unittest discover -s server/tests -v
node --check server/web/app.js
```

Python 테스트는 직접 작성한 가상 HTML fixture와 모의 응답을 사용합니다. 페이지 파싱, 중복 제거, 검색 조건, HTML 정제, URL 허용 목록, 리다이렉트, 파일 서명, 캐시와 구형 API 호환성을 검증하며 학교 서버에 요청하지 않습니다.

Android:

```sh
./gradlew :app:assembleDebug :app:testDebugUnitTest :app:lintDebug --no-daemon
```

Windows에서는 `./gradlew` 대신 `.\gradlew.bat`를 사용합니다. `local.properties`의 Android SDK 경로는 Android Studio가 기기별로 생성하며 커밋하지 않습니다. CLI에서는 `ANDROID_HOME`으로 설치된 SDK 위치를 지정할 수 있습니다.

## 라이브 원본 검증

크롤러나 다운로드 처리 변경 후 필요한 경우에만 실행합니다.

```sh
python scripts/live-smoke.py --school-article '<PDF가 있는 공지 경로>' --department-article '<HWP가 있는 학과 공지 경로>'
```

실제 학교·학과 1·2·마지막 페이지, 제목 검색, 식단, PDF·HWP 다운로드를 확인합니다. 검증 결과와 파일은 Git에서 제외된 `server/downloads/`에 저장합니다. 반복 실행이나 주기 실행 대신 fixture 기반 기본 테스트를 우선 사용합니다.

## Chrome 브라우저 테스트

`python scripts/demo-server.py`로 가상 데이터 서버를 실행하고 별도 터미널에서 아래 명령을 실행합니다.

```sh
node scripts/browser-tests.cjs
```

테스트 환경에 `playwright` 모듈과 Chrome이 있어야 합니다. 모듈을 공유 설치한 경우 `PLAYWRIGHT_MODULE`을 해당 모듈 경로로 지정할 수 있습니다. 결과는 `docs/browser-test-results.json`, 화면은 `docs/screenshots/`에 저장됩니다. 학교에 요청하지 않는 가상 검증이며, 기본 CI에서는 실행하지 않습니다.

## Android에서 로컬 API 사용

1. `python scripts/demo-server.py`로 가상 데이터 서버를 실행합니다.
2. 에뮬레이터 또는 USB 디버깅 기기를 연결하고 화면 잠금을 해제합니다.
3. 포트를 연결하고 검증용 앱을 빌드합니다.

```sh
adb reverse tcp:8765 tcp:8765
./gradlew :app:connectedDebugAndroidTest -PcampusApiBaseUrl=http://127.0.0.1:8765/ --no-daemon
```

이 설정은 debug 빌드에만 적용됩니다. debug의 HTTP 허용 대상도 127.0.0.1뿐이며, release API는 기존 Azure HTTPS 주소로 고정됩니다. 일반 APK를 만들 때는 `campusApiBaseUrl` 인자를 빼세요.

추가 기기 테스트는 공지 페이지·탭 상태 보존, JavaScript 비활성 상세 로딩, DownloadManager의 한글명 PDF 저장 및 읽기를 확인합니다. 다운로드 검증에는 서버가 생성한 가상 PDF를 사용합니다.

## 기존 검증 범위

기존 실데이터 검증 결과는 [구현 기록](IMPLEMENTATION.md), `live-test-results.json`, `android-test-results.txt`에 요약했습니다. `browser-test-results.json`은 가상 데이터로 재실행한 브라우저 테스트 결과입니다. iOS Safari와 물리적 Android 기기는 아직 검증하지 않았습니다. HWPX·DOCX·XLSX·ZIP은 모의 파일 기반 테스트이며, 원본 실제 다운로드는 PDF·HWP를 확인했습니다.

## Windows JDK 소켓 오류

일부 Windows JDK에서는 `Unable to establish loopback connection`이 발생할 수 있습니다. 기존 검증에서는 JDK의 Unix 도메인 소켓 임시 경로를 별도로 지정해 해결했습니다.

PowerShell에서 프로젝트 루트를 기준으로 실행하는 예:

```powershell
$socketTemp = Join-Path $PWD 'build/temporary-directory-for-jvm-unix-domain-socket-compatibility'
New-Item -ItemType Directory -Force $socketTemp | Out-Null
$env:JAVA_TOOL_OPTIONS = '-Djdk.net.unixdomain.tmpdir="' + $socketTemp + '"'
.\gradlew.bat :app:assembleDebug --no-daemon
```

이 설정은 해당 터미널에서만 적용합니다. 로컬 최초 검증에는 설치되어 있던 Gradle 8.14를 사용했고, GitHub 정리 작업에서 저장소 Wrapper의 Gradle 8.7로도 빌드·단위 테스트·Lint 통과를 확인했습니다. GitHub CI도 이 Wrapper를 사용합니다.
