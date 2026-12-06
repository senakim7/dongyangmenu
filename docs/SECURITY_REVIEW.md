# 공개 저장소 전환 및 APK 공유 전 점검

점검일: 2026-10-28 (한국 시간)

## 보완 결과 (2026-10-28)

- Retrofit 3.0.0, Gson 2.14.0으로 업데이트했다. 전이 의존성은 OkHttp 4.12.0, Okio 3.6.0이며, 해당 Retrofit의 Kotlin 메타데이터에 맞춰 Kotlin 2.1.21을 사용한다. Gradle 8.7·AGP 8.6은 유지했다.
- 최종 Maven 의존성 68개를 OSV에 다시 조회했으며 알려진 보안 권고 탐지 결과는 0건이었다. 이는 미공개 취약점이나 모든 코드의 안전성을 보증하지 않는다.
- 전용 RSA 3072비트 키로 서명한 **1.0.1 release APK**를 생성했다. `.signing/`은 Git 제외 및 현재 Windows 사용자 접근 권한만 설정했고, 비밀번호를 로그·명령줄에 출력하지 않는다.
- release APK의 서명 검증, 디버깅 비활성화, 운영 HTTPS 주소, API 35 에뮬레이터 설치·실행 및 `run-as` 접근 거부를 확인했다.
- APK SHA-256: `d8af227779a78aca53ec46a407ccde01c02ef6b49bfe3ed0a447b98daef06961`
- Python worker별 API 180회/분, 학교 원본 요청 30회/분, 다운로드 12회/분 및 동시 다운로드 2건 제한을 추가했다. 재시도·리다이렉트도 예산을 소비한다. 학교가 429를 반환하면 원본 조회에 공유 대기 시간을 적용한다.
- 학교 공지의 불필요한 학과 값, 같은 주 식단의 날짜별 캐시 중복을 정리했다. Azure host HTTP 실행·대기도 제한했다.
- 서버 테스트 **42개**, Android 단위 테스트 **debug 4개·release 4개**, debug/release 빌드·Lint가 통과했다. Lint 오류 0개, 경고는 debug 58개·release 52개다.
- Android API 35 기기 테스트 **3개** 통과: 공지 페이지 이동·탭 왕복 상태 유지, 안전한 상세 WebView, 한글 PDF 실제 저장·파일 읽기. 처음에는 테스트 에뮬레이터의 절전·Bluetooth 시스템 충돌이 발생했으며 임시 기기에서 이를 해소한 후 재실행했다. 실제 휴대폰 검증은 수행하지 않았다.
- 수정한 서버 어댑터로 학교 원본에 합계 5회 요청해 공지 1·2페이지 차이, PDF 240,913바이트·한글 파일명, 주간 식단을 확인했다. Azure Functions SDK로 함수 인덱싱과 429/Retry-After 응답도 확인했다.

**남은 운영 조치:** 기존 Azure 앱에 `server/`를 다시 배포해야 서버 제한이 적용된다. 한도는 Python 프로세스별이므로 Azure scale-out 전체의 지출 상한은 아니다. 배포 전에 기존 요금제의 스케일·예산 알림을 확인한다. 개인 서명 키 폴더는 본인 전용 암호화 저장소에 백업한다. 자세한 절차는 [RELEASE.md](RELEASE.md)에 있다.

아래는 보완 전 최초 점검 기록이다. 과거 APK의 해시·서명·의존성은 현재 release APK와 구분해서 읽는다.

## 최초 판단 (보완 전)

- **저장소 공개:** 점검 범위에서 공개를 막아야 할 비밀키 노출은 발견하지 않았다. 다만 아래 의존성 및 서버 남용 방어 보완을 먼저 권한다. 공개하면 소스와 과거 이력, Actions 로그가 열람되고 복제될 수 있다.
- **APK 공유:** 현재 파일은 디버그용이다. 동기들에게 지속적으로 배포할 파일은 취약점 권고 대상 의존성을 업데이트한 뒤, 개발자가 보관하는 전용 키로 서명한 release APK로 준비하는 것을 권한다.
- 저장소를 비공개로 유지하면서 APK 파일만 공유하는 것도 가능하다. APK 안에서도 운영 API 주소를 확인할 수 있으므로 서버 보호를 저장소 비공개 여부에 의존하면 안 된다.

최초 점검 시점에는 저장소 공개 설정, 운영 Azure 설정과 코드, APK 배포에 변경을 가하지 않았다.

## 확인한 범위와 결과

| 대상 | 결과 |
| --- | --- |
| 로컬 Git 전체 참조의 이력 | 커밋 2개, 객체 155개 중 고유 파일 객체 103개 검사 |
| 비밀값 패턴 검사 | GitHub 토큰, AWS 액세스 키, Azure AccountKey/SharedAccessKey/게시 프로필 비밀번호, 개인키, JWT, 비밀번호·토큰 대입 패턴에서 발견 없음 |
| 업로드 파일 | 실제 `local.settings.json`, `.env`, `local.properties`, 서명 키, APK가 추적되는 사례 없음. `local.settings.example.json`의 Storage 값은 빈 예시 |
| 커밋 이메일 | GitHub noreply 주소 사용 |
| GitHub 원격 | `senakim7/dongyangmenu`, private, 원격 main과 점검 커밋 일치 |
| Actions | 당시 CI 실행 두 건의 로그에서 개인키·GitHub 토큰·Azure 키·JWT 패턴 발견 없음 |
| CI 권한 | `contents: read`, checkout 자격 증명 유지 안 함. 현재 workflow는 테스트와 debug APK 생성 수행 |
| APK 두 파일 | 자격 증명 패턴과 Windows 사용자 경로 발견 없음. 운영 HTTPS API 주소 포함 |
| 배포된 서비스 | `/api/app`, `/api/Departments`, `/api/NoticePage?kind=school&page=1` 모두 HTTPS 200 응답. CSP, nosniff, no-referrer 헤더 확인 |
| 서버 회귀 테스트 | `python -m unittest discover -s server/tests -q`: 30개 통과. HTML 정리, 학교 도메인 제한, 리다이렉트 차단, 파일의 게시글 소속 검사 포함 |
| Android 의존성 | Gradle debugRuntimeClasspath의 고유 Maven 패키지 67개를 OSV에 조회. 아래 3개 보안 권고에 해당하는 버전 확인 |

패턴 검사는 비밀값이 전혀 없다는 보증이 아니다. Azure 관리 영역의 환경변수, RBAC, 배포 자격 증명, 요금·쿼터 설정 및 실제 운영 Python 패키지 버전은 확인하지 않았다. 부하 공격, 실제 CVE 악용, 휴대폰 전체 동작 분석, 백신 검사는 수행하지 않았다.

## 배포 전에 보완할 사항

### 1. 디버그 APK를 배포용으로 교체

`release/DongyangCampus.apk`를 Android SDK 도구로 직접 검사했다.

- 패키지: `com.example.dongyangmenu`, 버전 `1.0`, Android 14 이상
- `android:debuggable=true`
- 서명 검증 성공. 인증서 주체: `C=US, O=Android, CN=Android Debug`
- 파일 SHA-256: `e8faca8735e939befb2a110df62136d30ee3d1f98e7a6c4e4bef4c52bebd0d2a`
- 기능 권한은 INTERNET. AndroidX가 추가한 signature 수준 내부 권한도 존재한다. 카메라·연락처·위치·마이크·전체 저장소 접근 권한은 없다.

근거: `app/build.gradle.kts:21`, `.github/workflows/ci.yml:59`.

디버그 가능 설정 자체가 원격 침해를 증명하지는 않지만, 배포 시 불필요한 디버깅 접근을 허용한다. 현재 release용 서명 설정은 없고 CI도 debug 파일을 만든다. 전용 서명 키는 저장소에 넣지 않고 안전하게 백업해야 한다. 키와 비밀번호를 APK와 함께 공유하면 안 된다. 기존 debug 앱에서 새 키로 서명한 APK로 옮길 때는 기존 앱 삭제 후 설치가 필요할 수 있다.

[Android 디버그 설정 보안 안내](https://developer.android.com/privacy-and-security/risks/android-debuggable), [앱 서명과 업데이트](https://developer.android.com/studio/publish/app-signing)

### 2. 오래된 네트워크·JSON 의존성 업데이트

Retrofit 2.9.0의 전이 의존성으로 다음 버전이 선택된다. 두 APK의 DEX에서도 Gson 2.8.5와 OkHttp 3.14.9 버전 문자열을 확인했다.

| 라이브러리 | 선택된 버전 | 보안 권고 | 권고에 기록된 수정 버전 |
| --- | --- | --- | --- |
| Gson | 2.8.5 | [CVE-2022-25647](https://github.com/advisories/GHSA-4jrv-ppp4-jm57) | 2.8.9 |
| OkHttp | 3.14.9 | [CVE-2021-0341](https://github.com/advisories/GHSA-3cqm-mf7h-prrj) | 4.9.2 |
| Okio | 1.17.2 | [CVE-2023-3635](https://github.com/advisories/GHSA-w33c-445m-f8w7) | 1.17.6 또는 3.4.0 |

표의 수정 버전은 해당 권고의 최소 수정 버전이며 현재 배포에 사용할 버전 추천은 아니다. 호환되는 유지보수 버전을 선택하고 최종 전이 의존성까지 다시 검사해야 한다.

근거: `app/build.gradle.kts:61` 및 Gradle 의존성 해석 결과.

이는 버전 기준 탐지다. 해당 앱에서 3건 모두 악용 가능하다는 의미는 아니다. Gson 권고는 내부 클래스의 Java 역직렬화에 관련되며 앱 소스에서 ObjectInputStream 사용은 발견하지 않았다. OkHttp 권고는 인증서 호스트 검증과 관련되며, 앱의 API 주소는 고정된 HTTPS 주소다. Okio 권고는 비정상 gzip 입력에 의한 클라이언트 서비스 거부와 관련된다. 실제 공격 가능성을 검증하지 않았으며 배포 전에 의존성 정리를 권한다.

### 3. 공개 API 및 다운로드 요청의 남용 제한

근거: `server/function_app.py:13`, `server/school.py:91`, `server/school.py:185`, `server/school.py:265`.

공개 학교 정보 조회를 위해 API는 익명 GET을 허용한다. 목록·상세·식단에는 프로세스별 TTL/LRU 캐시가 있고, 크기·시간 제한과 리다이렉트 검증도 있다. 그러나 코드에는 호출자별 속도 제한이나 다운로드 동시 실행 제한이 없다. 첨부파일은 요청할 때마다 원본 학교 서버에서 다시 받아 메모리에 올린다. 한 파일의 상한은 25MiB다.

추가로 학교 공지에서는 의미 없는 `dept_code`도 캐시 키에 들어간다. 학교에 요청하지 않는 mock 검사에서 같은 학교 1페이지에 서로 다른 dept 값 두 개를 전달하면 원본 조회가 두 번 발생함을 확인했다. 임의 검색어도 별도 캐시 키가 된다. 캐시만으로 요청 남용을 막을 수 없다.

영향은 학교 서버 트래픽 증가, 앱 응답 지연 및 Azure 사용량 증가다. Azure 외부 계층에 별도 제한이 있는지는 확인하지 않았다. 서버의 전역 원본 요청 예산, 다운로드 동시 실행·요청 빈도 제한, 불필요한 캐시 키 정규화를 보완하고 현재 Azure 요금제의 한도와 알림을 확인하는 것을 권한다. APK에 고정 비밀키를 넣는 방식은 추출될 수 있어 남용 방어책이 되기 어렵다.

## 현재 적용되어 있는 방어

- 앱의 기본 API 주소는 HTTPS이며 인증서를 무시하는 TrustManager나 오류 우회 코드는 발견하지 않았다. debug에서만 로컬 개발용 127.0.0.1 HTTP를 허용한다.
- 상세 WebView는 JavaScript·파일 접근·콘텐츠 접근을 끄고 혼합 콘텐츠를 차단한다. JavaScript 인터페이스를 추가하지 않는다.
- 서버는 본문의 허용 태그와 속성만 보존하며 script, 이벤트 속성, iframe 등을 제거한다. 웹에는 CSP를 적용한다.
- 프록시는 HTTPS 학교 도메인과 정해진 게시글 경로만 허용하고, 모든 리다이렉트의 목적지도 검사한다. 파일 ID가 해당 공개 게시글의 첨부 목록에 있어야 한다.
- 파일명에 제어 문자·경로 구분자를 제거하고 UTF-8 Content-Disposition을 사용한다. 파일의 기본 형식과 최대 크기도 검사한다. 이 검사는 첨부 문서의 악성코드 검사를 대신하지 않는다.
- 학교 로그인 쿠키·학생 계정을 전달하거나 인증 우회로 파일을 받는 코드는 없다.
- 저장하는 설정은 학과 선택 및 공개 공지 캐시다. `allowBackup=true`와 기본 백업 규칙은 현재 민감 데이터가 없어 낮은 우선순위지만, 로그인·토큰 등을 추가하면 별도 저장 및 백업 정책 검토가 필요하다.
- 최초 점검 이후 공개용 저장소의 테스트 HTML과 화면 캡처를 가상 데이터로 교체했다.

## 공개·공유를 준비하는 순서

1. 네트워크·JSON 라이브러리를 업데이트하고 의존성 조회, 앱 빌드 및 주요 화면·첨부파일 동작을 다시 확인한다.
2. 개발자 전용 키로 서명한 release APK를 만들고 debuggable 비활성화, 서명 검증, 실제 기기 설치와 운영 HTTPS 연결을 확인한다.
3. 서버 요청 남용 방어를 보완하고 기존 Azure 배포 절차로 검토·배포한다. 요금제 한도와 사용량 알림도 확인한다.
4. 공유할 파일의 버전·서명·SHA-256을 기록한다. 최신 APK와 서명 키 파일을 혼동하지 않도록 한다.
5. 저장소를 공개할 때 소스·이력·로그와 학교 콘텐츠가 공개된다는 점을 확인한다. [GitHub 공식 공개 범위 안내](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility)

최초 점검의 APK는 테스트 파일이었다. 위 보완 결과와 남은 운영 조치를 확인한 뒤 현재 release APK를 공유한다.
