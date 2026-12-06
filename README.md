# 동양 캠퍼스 · Dongyang Campus

동양미래대학교의 **대학 공지, 학과 소식, 주간 학식**을 한곳에서 확인하는 학생용 정보 서비스입니다. Kotlin Android 앱과 모바일 우선 웹 화면이 하나의 Azure Functions 백엔드를 사용합니다.

[![CI](https://github.com/senakim7/dongyangmenu/actions/workflows/ci.yml/badge.svg)](https://github.com/senakim7/dongyangmenu/actions/workflows/ci.yml)

[개발 환경](docs/DEVELOPMENT.md) · [API 안내](docs/API.md) · [Azure 배포](docs/DEPLOYMENT.md) · [구현·검증 기록](docs/IMPLEMENTATION.md)

> 학교 홈페이지의 공개 정보를 전달하는 비공식 프로젝트입니다. 중요한 일정과 변경 사항은 원본 게시글을 확인해 주세요.

## 화면 미리보기

![동양 캠퍼스 웹 대시보드](docs/screenshots/home-1280.png)

| Android 앱 | 모바일 웹 | 공지 상세 |
|:---:|:---:|:---:|
| <img src="docs/screenshots/android-home.png" width="230" alt="Android 홈 화면"> | <img src="docs/screenshots/home-390.png" width="230" alt="모바일 웹 홈 화면"> | <img src="docs/screenshots/detail-390.png" width="230" alt="모바일 공지 상세와 첨부파일"> |

화면의 공지·식단·첨부파일은 가상 데이터입니다. `python scripts/demo-server.py`로 학교에 접속하지 않고 같은 화면을 확인할 수 있습니다.

## 주요 기능

- **홈 대시보드** — 오늘의 식단과 최근 대학·학과 공지, 전체 보기와 새로고침
- **전체 공지 조회** — 원본 사이트의 페이지별 조회, 이전·다음·번호 이동, 제목 검색
- **안전한 상세 화면** — 제목·작성자·날짜, HTML 정제, 표 가로 스크롤, 이미지 비율 유지
- **첨부파일 다운로드** — 한글 파일명, 파일 형식 표시, 게시글에 연결된 파일만 허용하는 다운로드 프록시
- **주간 식단** — 원본의 실제 날짜와 식사 구분, 제공되지 않은 메뉴 안내
- **반응형·다크 모드** — 모바일 하단 메뉴, 데스크톱 사이드바, 웹 테마 선택과 Android 시스템 테마

## 기술 구성

| 영역 | 사용 기술 |
|---|---|
| Android | Kotlin 2.2.21, Android XML/ViewBinding, Material 3, Retrofit 3/Gson, target SDK 36 |
| 웹 | HTML, CSS, JavaScript — 별도 프론트엔드 프레임워크 없음 |
| API·크롤러 | Python, Azure Functions v2 프로그래밍 모델, requests, BeautifulSoup |
| 데이터 처리 | 프로세스 메모리 TTL/LRU 캐시 — 별도 DB·Redis 없음 |
| 테스트 | Python unittest, Chrome/Playwright, Android JUnit/Espresso, Android Lint |
| 운영 | 기존 Azure Function App, Functions Runtime 4 |

Android는 현재 **Android 14(API 34) 이상**을 대상으로 합니다. 기존 프로젝트의 SDK 범위를 유지했습니다.

## 빠르게 실행하기

### 웹·백엔드

Python 3.11 환경에서 저장소 루트를 기준으로 실행합니다.

```sh
git clone https://github.com/senakim7/dongyangmenu.git
cd dongyangmenu
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r server/requirements.txt
python server/service.py
```

macOS / Linux:

```sh
source .venv/bin/activate
python -m pip install -r server/requirements.txt
python server/service.py
```

브라우저에서 **http://127.0.0.1:8765/api/app**을 엽니다. 로컬 서버와 Azure Functions는 같은 라우터·크롤러 코드를 사용합니다.

### Android

1. Android Studio에서 **저장소 루트**를 엽니다.
2. JDK 17, Android SDK 36, Build Tools 35.0.0을 준비하고 Gradle Sync를 실행합니다.
3. Android 14 이상 기기에서 실행합니다.

```sh
# macOS / Linux
./gradlew :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

```powershell
# Windows
.\gradlew.bat :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

APK 생성 위치: `app/build/outputs/apk/debug/app-debug.apk`.

동기들에게 공유할 서명된 release APK는 Windows에서 `.\scripts\build-release.ps1`로 만듭니다. 최초 실행 때 생성되는 `.signing/`은 개인 서명 키와 비밀번호가 있는 로컬 전용 폴더이며 Git에서 제외합니다. 백업 및 설치 방법은 [APK 배포 안내](docs/RELEASE.md)를 확인하세요.

Play 출시 후보 AAB도 같은 명령으로 생성합니다. 현재 버전은 1.1.0이며 개인정보처리방침·오픈소스 라이선스·문의 메뉴를 설정에서 제공합니다. **Azure 지역·로그 보관 설정 확인과 공개 방침 URL 배포는 제출 전에 완료해야 합니다.** [Play 출시 준비](docs/PLAY_STORE.md)에 확인 항목과 AAB·서명 절차를 정리했습니다.

## GitHub에서 APK 받기

`main` 푸시, PR 또는 수동 실행 시 GitHub Actions가 서버 테스트와 Android 빌드·단위 테스트·Lint를 실행합니다.

1. 저장소의 **Actions → CI**를 엽니다.
2. 성공한 실행을 선택합니다.
3. **Artifacts → DongyangCampus-debug-apk**를 내려받아 압축을 풉니다.
4. APK를 Android 14 이상 휴대폰에 옮겨 설치합니다.

Artifacts는 14일 동안 보관합니다. 다운로드에는 GitHub 로그인이 필요합니다. 설치 테스트용 debug APK이며 스토어 배포용 서명은 포함하지 않습니다. 빌드 환경마다 debug 서명이 달라 기존 앱 위에 업데이트 설치가 되지 않을 수 있습니다.

## 저장소 구조

```text
.
├── app/                       # Kotlin Android 앱과 기기 테스트
├── server/
│   ├── function_app.py         # Azure Functions 진입점
│   ├── service.py              # HTTP 라우터와 로컬 개발 서버
│   ├── school.py               # 원본 크롤링·캐시·HTML 정제·다운로드
│   ├── host.json               # Azure Functions 프로젝트 루트 설정
│   ├── web/                   # 반응형 웹 화면
│   └── tests/                 # 단위 테스트와 가상 HTML fixture
├── scripts/                   # 선택적으로 실행하는 라이브·브라우저 검증
├── docs/                      # 실행·API·배포·검증 문서와 화면 캡처
└── .github/workflows/ci.yml    # 자동 테스트·APK 빌드
```

## 테스트

학교에 접속하지 않는 기본 테스트:

```sh
python -m unittest discover -s server/tests -v
node --check server/web/app.js
```

2026-10-28 보안 보완 검증: 서버 42개, Android 단위 테스트 debug·release 각각 4개, API 35 기기 테스트 3개 통과. 서명된 release 1.0.1 APK를 검증했고 Maven 의존성 68개 OSV 조회에서 알려진 보안 권고는 탐지되지 않았습니다. [보안 보완 기록](docs/SECURITY_REVIEW.md)과 [배포용 APK 안내](docs/RELEASE.md)를 확인하세요.

2026-10-29 Play 준비 검증: 서버 46개, Android 단위 테스트 debug·release 각각 4개, AAB에서 생성한 APK의 Android 16 기기 테스트 6개 통과. 법적 고지의 모바일 웹 표시 10개 화면 크기 조합과 서명된 1.0.1→1.1.0 업데이트를 확인했습니다. 상세 결과는 [Play 검증 기록](docs/play-test-results.json)에 있습니다.

2026-10-25 최초 개편 검증 기록:

| 항목 | 결과 |
|---|---|
| 백엔드 회귀·보안·호환성 테스트 | 30개 통과 |
| Chrome 반응형·목록·검색·다운로드 검증 | 25개 통과 |
| Android API 35 에뮬레이터 테스트 | 3개 통과 |
| 화면 너비 | 360 · 390 · 430 · 768 · 1280px, 홈 1440px 추가 |
| 실제 파일 저장 | 한글명 PDF 240,913바이트 / HWP 73,216바이트 |
| Android 빌드·Lint | 성공, 오류 0개·경고 57개 |

라이브 테스트, 테스트 근거와 미검증 범위는 [개발 안내](docs/DEVELOPMENT.md)와 [검증 보고서](docs/IMPLEMENTATION.md)에 정리했습니다. 라이브 학교 요청은 CI에서 실행하지 않습니다.

## Azure 배포

VS Code에서는 **`server/` 폴더를 별도로 열거나** 저장소의 `Azure-Server.code-workspace`를 엽니다. Azure 확장의 `Workspace → Local Project server → Deploy to Azure…`에서 기존 `dongyangmenu-2026`을 선택합니다.

CLI로 배포할 경우:

```sh
cd server
func azure functionapp publish dongyangmenu-2026 --build remote
```

배포 후 웹 경로는 `https://dongyangmenu-2026.azurewebsites.net/api/app`입니다. 이 저장소의 CI는 테스트와 APK 생성만 수행합니다. Azure 자동 배포와 GitHub Secrets는 설정하지 않았습니다. 자세한 순서와 오류 해결은 [배포 안내](docs/DEPLOYMENT.md)를 확인하세요.

## 설정 파일 관리

개인 SDK 경로, 로컬 Azure 설정, 인증 정보, 서명 키, APK·빌드 산출물, 학교에서 내려받은 문서는 `.gitignore`로 제외합니다. 로컬 Azure 설정이 필요하면 `server/local.settings.example.json`을 복사해 `server/local.settings.json`으로 사용하세요.

기여 방법은 [CONTRIBUTING.md](CONTRIBUTING.md)를 참고하세요.
