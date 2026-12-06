# 개편 결과 및 검증 보고서

작성일: 2026-10-25 (Asia/Seoul). 운영 배포는 수행하지 않았습니다.

## 1. 기존 구조와 문제 원인

| 항목 | 확인 결과 |
|---|---|
| 현재 폴더 | Kotlin 1.9, Android XML/ViewBinding, AndroidX, Material 3, Retrofit 2.9/Gson. 기존 웹 프론트엔드는 없음 |
| 백엔드 위치 | 기존 별도 Python 프로젝트에서 `server/`로 통합 |
| 서버 기술 | Azure Functions Python v2 프로그래밍 모델, Functions Runtime ~4, requests, BeautifulSoup |
| 학교 공지 원본 | `https://www.dongyang.ac.kr/bbs/dmu/677/artclList.do` (기존에는 `/dmu/4904/subview.do`) |
| 학과 공지 원본 | `/combBbs/dmu/{board_id}/list.do` |
| 식단 원본 | `/diet/dmu/13/view.do` |
| DB·캐시 | 기존 백엔드 DB·캐시 없음. Android SharedPreferences에 만료 없는 공지 배열 저장 |
| 기존 API | `GetSchoolNotice`, `GetDeptNotice?dept_code=...`, `GetSchoolMenu`: 모두 JSON 배열 |
| 공지 모델 | title, author, date, link |
| 식단 모델 | day, menu. 실제 날짜가 없어 오늘을 정확히 구분할 수 없었음 |
| Azure | `dongyangmenu-2026.azurewebsites.net`에 연결되는 Python Azure Functions. 유료 플랜 SKU·리소스 그룹은 관리 API 접근 없이 확인 불가 |

기존 크롤러가 첫 페이지에만 요청하고 학교 공지 일반 글을 최대 20개로 제한했습니다. 원본에는 페이지당 일반 공지 10개와 별도 고정 공지가 있습니다. 같은 고유 게시글이 고정·일반 영역에 중복됩니다. Android는 제목으로만 중복 제거해 동일 제목의 다른 글을 잃을 수 있었습니다. 학과 캐시도 학과 구분 없이 공유했습니다.

상세는 원본 홈페이지를 JavaScript 활성 WebView로 열고 표 전체를 강제로 고정 레이아웃으로 축소했습니다. 첨부파일 다운로드 처리도 없었습니다. Retrofit이 화면마다 새로 생성되고, Fragment의 뷰가 없어진 뒤 도착한 응답에도 바인딩을 참조할 위험이 있었습니다.

## 2. 구현

웹은 외부 UI 프레임워크 없이 HTML/CSS/JavaScript로 구성하고 기존 Azure Functions에서 정적 파일을 제공합니다. 동일 출처 API라 CORS 우회 설정이 필요 없습니다. Android의 기존 Kotlin·Material·Retrofit은 그대로 사용합니다.

- 화이트·블루 대시보드, 실제 오늘 식단, 최근 학교·학과 공지와 전체 보기.
- 모바일 하단 내비게이션, 데스크톱 사이드바와 2열 카드.
- 명시적 로딩 스켈레톤·빈 결과·오류·재시도, 키보드 포커스·본문 바로가기·상태 알림.
- 시스템/라이트/다크 테마와 기기별 학과 설정. Android는 시스템 다크 모드 지원.
- 최신 공지 홈은 날짜순, 전체 목록은 고정 공지를 분리 표시하고 그 안에서 최신순.

### 공지 페이지 API

```text
GET /api/NoticePage?kind=school&page=2&q=장학
GET /api/NoticePage?kind=department&dept_code=CSE&page=2&q=PCCE
```

```json
{
  "items": [{"id":"900003","title":"...","author":"...","date":"2026.10.23","link":"https://www.dongyang.ac.kr/...","is_pinned":false}],
  "page":2,
  "total_pages":557,
  "total_count":5567,
  "has_previous":true,
  "has_next":true,
  "query":"장학",
  "updated_at":"ISO 8601 UTC"
}
```

예시는 필드 설명용이며 검색에 따른 실제 페이지·게시물 수는 원본을 따릅니다. 학교는 `page`, `srchColumn=sj`, `srchWrd`를, 학과는 `page`, `findType=sj`, `findWord`를 전송합니다. 요청한 원본 한 페이지만 가져옵니다. 전체를 수집하거나 일부 배열을 페이지처럼 잘라 반복하지 않습니다.

원본 `_curPage`가 요청한 페이지와 일치하는지 검사하고 `_totPage`로 전체 페이지 수를 구합니다. 명시적으로 제공하는 총 게시물 수만 반환하며, 학과의 총 게시물 수는 `null`입니다. 고유 게시글 ID로 중복을 합칩니다. 학과의 JavaScript 링크는 공개 함수 인자에서 원본 게시글 경로를 복원합니다.

웹은 URL hash에 게시판·페이지·검색어·상세에서 돌아갈 목록 주소를 저장합니다. 뒤로 가기 시 조건과 스크롤을 복원합니다. 이전/다음·페이지 번호·직접 페이지 입력을 제공하고 마지막 페이지의 다음 버튼을 비활성화합니다. Android도 탭별 Fragment를 유지하고 페이지·검색·스크롤을 저장합니다.

### 상세와 첨부파일

`GET /api/NoticeDetail?article=/bbs/demo/900/900003/artclView.do`는 제목·작성일·작성자·원본 주소·정제된 HTML·첨부파일 목록을 반환합니다. 허용 태그만 보존하며 script, iframe, SVG, 폼, 이벤트 속성, 고정 폭과 인라인 스타일을 제거합니다. 표는 가로 스크롤, 이미지는 비율 유지, 긴 주소는 줄바꿈합니다. 원본 링크를 별도로 제공합니다. 원본에 부서가 없는 경우 작성자를 그대로 표시하고 부서를 생성하지 않습니다.

다운로드 API는 `article`과 `file_id`를 받습니다. 임의 파일 URL은 입력으로 받지 않습니다. 해당 게시글에서 파싱된 첨부파일과 일치해야 하고, HTTPS 학교 도메인 허용 목록과 모든 리다이렉트를 검사합니다. 인증 쿠키를 전달하거나 로그인을 우회하지 않습니다. 개별 파일은 최대 25MiB입니다. 크기 초과 시 원본에서 다운로드하도록 안내합니다.

파일 ID는 게시글 ID와 다릅니다. 예: 게시글 900003의 첫 첨부파일은 901001입니다. 원본 상대경로를 절대경로로 변환하고 원본 게시글을 Referer로 전송합니다. 정상 파일의 바이트·Content-Type·Content-Length·UTF-8 `filename*`을 전달합니다. HTML 로그인/오류 페이지와 잘못된 PDF·HWP·압축 문서 서명을 거부합니다. 웹은 Blob 다운로드, Android는 DownloadManager를 사용하고 실패 상태를 안내합니다.

PDF/HWP/HWPX/DOCX/XLSX/ZIP의 형식과 이름을 표시하며, 원본이 파일 크기를 제공하지 않으면 추정 크기를 표시하지 않습니다. 라이브 파일 열기 검증은 PDF, 라이브 파일 저장·서명 검증은 PDF와 HWP까지입니다. HWPX/DOCX/XLSX/ZIP은 모의 바이트 기반 자동 테스트로만 검증했습니다. Android DownloadManager의 한글명 PDF 저장 및 파일 읽기는 API 35 에뮬레이터에서 검증했습니다. iOS Safari와 물리적 Android 실기기는 미검증입니다.

### 식단·성능

`GET /api/MenuPage?date=2026-10-25`는 원본의 실제 날짜와 메뉴를 반환합니다. 날짜가 오늘과 일치할 때만 오늘 카드에 표시합니다. 현재 날짜 기준 90일 이내 조회를 허용하며, 원본에 없는 메뉴나 조식·석식을 생성하지 않습니다. `[점심]` 등 명시적 표시가 있을 때만 식사 구분을 제공합니다. 원래 제공하던 한식 메뉴 영역을 유지합니다.

백엔드는 목록 2분, 상세 5분, 식단 10분의 프로세스 메모리 TTL/LRU 캐시를 사용합니다. 캐시 키에 게시판·학과·페이지·검색어·날짜를 포함하며 최대 128개를 보관합니다. 잠금으로 동시에 같은 학교 정보를 중복 수집하지 않습니다. 학교 요청은 연결 5초/읽기 15초, 제한된 1회 재시도로 처리합니다. 웹에도 2분 캐시와 진행 중 요청 공유, 타임아웃, 1회 재시도, 늦게 도착한 화면 응답 차단이 있습니다. 별도 Redis·DB는 추가하지 않았습니다. 캐시는 Azure 인스턴스별이며 분산 캐시는 아닙니다.

## 3. 주요 변경 파일

| 파일 | 역할 |
|---|---|
| `server/school.py` | 원본 페이지별 크롤링, 검색, 파싱, HTML 정제, 캐시, 파일 검증 |
| `server/service.py` | 공통 라우터와 로컬 서버 |
| `server/function_app.py` | 기존 Azure Functions Python v2 진입점 |
| `server/host.json`, `requirements.txt`, `.funcignore`, `local.settings.example.json` | 기존 런타임 유지와 배포 구성 |
| `server/legacy_function_app.py` | 원본 백엔드 로컬 보관본, Git·배포 제외 |
| `server/web/index.html`, `styles.css`, `app.js` | 반응형 웹앱 전체 화면 |
| `server/tests/test_school.py`, `server/tests/fixtures/*.html` | 가상 HTML을 사용하는 회귀·보안·응답 테스트 |
| `app/build.gradle.kts`, `app/src/debug/**` | BuildConfig API 주소, 디버그 전용 로컬 연결 |
| `SchoolClient.kt`, `CampusUi.kt`, `HomeFragment.kt` | Android 공통 통신·캐시·UI·대시보드 |
| `MainActivity.kt`, `NoticeFragment.kt`, `MenuFragment.kt` | Android 화면 이동·페이지·검색·식단 |
| `WebViewActivity.kt` | JavaScript 비활성 상세, 원본 열기, 첨부파일 다운로드 |
| `SchoolNotice.kt`, `SchoolMenu.kt`, `NoticeAdapter.kt`, `MyPrefs.kt` | 모델·고정 표시·캐시 오류 내성 |
| `app/src/main/res/menu/bottom_nav_menu.xml`, `drawable/ic_home.xml` | 홈 포함 내비게이션 |
| `drawable/ic_campus_{foreground,background}.xml`, `mipmap-anydpi/ic_launcher*.xml`, `layout/fragment_settings.xml` | 캠퍼스 아이콘과 설정 화면 |
| `res/values/{colors,strings,themes}.xml`, `res/values-night/{colors,themes}.xml` | 일관된 이름·색·다크 테마 |
| `res/layout/{activity_main,item_notice}.xml` | 내비게이션 색과 공지 카드 |
| `CampusNavigationTest.kt`, `scripts/live-smoke.py`, `scripts/browser-tests.cjs` | 기기·라이브 API·브라우저 검증 |
| `.gitignore`, `README.md`, `docs/*` | 로컬 설정·다운로드 제외 및 실행·검증 기록 |

Android 파일 경로의 기본 디렉터리는 `app/src/main/java/com/example/dongyangmenu/`입니다.

## 4. 검증 결과

- Python 회귀 테스트 30개 통과. 기존 백엔드 가상환경의 requests 2.32.5·BeautifulSoup 4.14.3으로도 통과.
- 실제 학교 공지: 1→2페이지 비중복, 557페이지→556페이지, 제목 `장학` 검색 확인.
- 실제 CSE 학과 공지: 1→2페이지 비중복, 55페이지→54페이지, 제목 `PCCE` 검색 확인.
- 실제 식단: 지정 주간 5일과 날짜 확인. 일요일인 10월 25일에 임의 메뉴를 표시하지 않음.
- Chrome 브라우저 자동 테스트 25개 통과. 360/390/430/768/1280px와 1440px 홈, 상세, 넓은 표·긴 URL·이미지 비율, 검색 후 목록 상태 복원, 오류·빈 결과, 다크 모드 포함.
- Chrome 실제 다운로드: 한글명 PDF 240,913바이트 저장. pypdf로 10페이지 파싱하고 Poppler로 첫 페이지 렌더링 확인.
- 실제 학과 첨부 HWP: 73,216바이트 저장, 정상 OLE/HWP 파일 서명 확인.
- Android `assembleDebug`, `testDebugUnitTest`, `lintDebug` 성공. Lint 오류 0개, 경고 57개(기존 버전·하드코딩 문자열·번역 관련 포함). 운영 targetSdk 34는 유지.
- Azure Functions SDK에서 Python 함수 인덱싱과 HTTP catch-all 바인딩 확인. 실제 Azure 배포·클라우드 런타임 실행은 미검증.
- Android API 35 Pixel 8a 에뮬레이터에서 추가 화면 테스트 3개 통과: JavaScript 비활성 상세 로드, 공지 1→2페이지 및 학식 탭 왕복 후 페이지 유지, DownloadManager 한글명 PDF 240,913바이트 저장·ContentResolver로 PDF 서명 재확인. 결과는 `docs/android-test-results.txt` 참조. 초기 잠금·절전 및 에뮬레이터 Bluetooth 서비스 중단을 해소한 뒤 재실행했습니다.

공개용 화면 캡처와 `browser-test-results.json`은 가상 데이터로 다시 생성했습니다. `live-test-results.json`은 위 작성일의 라이브 검증 수치를 기록합니다.

## 5. 배포와 자동화

기존 `.vscode/settings.json`은 Python v2, Functions Runtime ~4, `scmDoBuildDuringDeployment=true`, `deploySubpath=.`를 지정합니다. VS Code Azure Functions 확장에서 이 폴더를 배포하면 원격 빌드를 사용하는 구성입니다. `.vscode/tasks.json`은 pip 설치 후 `func host start`로 로컬 실행합니다.

최초 분석 시 별도 백엔드에는 `.github/workflows`와 Git remote가 없었고, Android 폴더도 Git 저장소가 아니었습니다. 이후 이 프로젝트의 GitHub 정리 작업에서 `.github/workflows/ci.yml`을 추가했습니다. 현재 CI는 테스트와 APK 생성을 자동 실행하며 Azure 운영 배포는 수행하지 않습니다. Azure Portal Deployment Center의 별도 연결 여부는 관리 계정에서 확인해야 합니다.

운영 반영 전 조치:

1. 현재 운영 코드의 배포 원본과 Azure Portal의 Python 버전·호스팅 플랜·Deployment Center 연결을 확인합니다. 발견된 로컬 원본이 현재 배포본과 완전히 동일한지는 배포 아티팩트 없이 증명할 수 없습니다.
2. 현재 배포 패키지를 백업하고 `server/`의 테스트 결과를 검토합니다. 기존 Azure 환경변수·Secret·Storage 설정을 유지합니다. `local.settings.example.json`을 운영에 업로드하지 않습니다.
3. Azure Functions Core Tools에서 `server/` 기준 `func azure functionapp publish dongyangmenu-2026 --build remote`를 실행합니다. 이 작업에서 실행하지 않았습니다.
4. 운영 `/api/NoticePage`, `/api/NoticeDetail`, `/api/MenuPage`, `/api/app`과 구형 API 3개의 응답을 확인하고 PDF·HWP를 다시 다운로드합니다.
5. 이후 Android 앱을 배포합니다. 새 서버 배포 전에도 최신 목록·주간 식단은 기존 API로 대체 표시합니다. 검색·과거 페이지·정제 상세는 새 API 배포가 필요하며, 준비되지 않았으면 명확하게 안내하고 원본 열기를 제공합니다.

추가 유의 사항: 기존 학과 매핑에서 `ARVR`와 `VIS`가 같은 게시판 70을 가리킵니다. 근거 없이 다른 번호를 만들지 않고 보존했습니다. 이 두 학과의 공식 게시판 분리가 필요하면 학교의 실제 연결을 확인해야 합니다. 브라우저 라이브 검증은 CSE를 사용했으며 24개 학과 전체를 개별 검증하지 않았습니다.

## 6. 빌드 재현

JDK 17과 Android SDK 34를 사용합니다. 저장소의 Gradle Wrapper로 실행하며 Windows에서는 `.\gradlew.bat`를 사용합니다. 최초 로컬 검증에는 설치되어 있던 Gradle 8.14를 사용했고, GitHub 정리 작업에서 Wrapper의 Gradle 8.7 빌드·단위 테스트·Lint도 통과했습니다.

Windows JDK의 Unix 도메인 소켓 임시 경로 오류를 피하는 방법과 운영체제별 명령은 [개발 안내](DEVELOPMENT.md)에 정리했습니다. 개인 PC의 절대 경로나 운영 설정을 저장소에 포함하지 않습니다.
