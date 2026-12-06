# Google Play 출시 준비 · 1.1.0

## 빌드된 결과와 현재 상태

- 앱 식별자: `com.example.dongyangmenu` (기존 APK 업데이트 호환성을 위해 유지)
- versionCode 3 / versionName 1.1.0
- compileSdk / targetSdk 36, minSdk 34 (Android 14 이상)
- AGP 8.11.1 / Gradle 8.14 / Kotlin 2.2.21 / JDK 17
- 설정에서 개인정보처리방침, 오픈소스 라이선스, 개발자 문의를 열 수 있다.
- 법적 고지는 APK/AAB에 포함되며 JavaScript·파일·네트워크 접근을 끈 화면에서 오프라인으로 읽을 수 있다.
- 동일 HTML은 기존 Azure Functions의 `/api/privacy`, `/api/licenses`에서 제공하도록 준비했다.
- 앱에서 선택한 학과·공개 캐시가 자동 백업되지 않도록 Android 백업 규칙을 명시했다.

**빌드 가능한 AAB 후보와 스토어 제출 승인 상태는 별개다.** 현재 Azure 로그 설정을 확인하지 못했기 때문에 개인정보처리방침에는 검토 중 표시가 있다. 아래 운영 확인을 완료한 뒤 제출해야 한다. 학교 콘텐츠 재이용 범위·스토어 등록·테스터 모집도 별도 확인이 필요하다. 이 저장소의 CI는 스토어에 업로드하거나 출시하지 않는다.

## 1. 개인정보처리방침 확정

문의 이메일은 사용자가 지정한 `djkcookie3800@gmail.com`, 운영자 표기는 기존 공개 개발자명 `senakim7`이다. 최초 문서 수정일은 2026-10-29다. 앱·스토어의 실제 명칭·운영자와 맞추어 유지한다.

Azure for Students는 구독 유형이다. 기존 Function App을 그대로 사용하며 별도의 유료 클라우드 서비스를 추가할 필요가 없다. 실제 처리 지역·로그 설정은 이 구독 이름만으로 알 수 없다.

Azure Portal에 운영 계정으로 로그인한 뒤 다음을 확인한다.

1. 기존 `dongyangmenu-2026` Function App의 개요에서 위치와 연결된 모니터링 리소스를 확인한다.
2. Application Insights / 연결된 Log Analytics Workspace가 있으면 수집 중인 요청·오류·의존성·IP 기반 위치 정보와 실제 로그 테이블별 보관기간을 확인한다. 여러 보관기간이 있으면 개인정보처리방침에 구분해 반영한다. 로그가 없다고 확인된 경우에만 보관기간을 0으로 기록한다.
3. App Service HTTP 로깅, 진단 설정의 Storage·외부 전송 대상도 함께 확인한다. 계정 키·연결 문자열·개인 로그 원문을 저장소나 스크린샷에 넣지 않는다.
4. 국외 처리 여부·처리 위치·Microsoft 및 문의 이메일 서비스의 처리 범위, 보관·삭제 방침을 확인해 문서와 실제 운영을 맞춘다. Azure 기본값을 실제 설정으로 가정하지 않는다.

`server/legal/privacy-config.json`의 다음 항목에 확인 결과를 기록한다.

```json
{
  "azure_region": "실제 확인한 지역",
  "azure_log_retention_days": 30,
  "azure_settings_verified": true
}
```

위 30일은 형식 예시이며 현재 서버의 값이 아니다. `azure_settings_verified`는 설정과 문서 전체를 확인한 후에만 true로 바꾼다. 여러 로그 유형·전송 경로가 있으면 단일 숫자만으로 충분하지 않을 수 있으므로 `scripts/generate-privacy.py` 문구도 실제 처리 방식에 맞춘다.

```powershell
python scripts/generate-privacy.py
python scripts/check-play-readiness.py --strict
.\scripts\build-release.ps1
```

문의 자료는 해결 후 30일 이내 삭제하는 운영 방침을 문서에 정했다. 운영자는 Gmail의 보관·휴지통을 포함해 이 방침을 실제로 이행해야 한다. 적용할 수 없다면 보관 방침과 문서를 먼저 조정한다.

기존 `server/`를 Azure에 배포한 다음 아래 주소가 로그인 없이 열리고 검토 중 표시가 제거된 최종 문서를 보여 주는지 확인한다.

`https://dongyangmenu-2026.azurewebsites.net/api/privacy`

이 URL을 Play Console 개인정보처리방침 URL에 등록한다. 현재 로컬 문서 생성만으로 운영 URL 배포가 완료되는 것은 아니다.

## 2. 데이터 보안 선언

앱에는 계정·광고·행동 분석 SDK가 없지만 이를 근거로 모든 항목에 수집 없음을 자동 선택하지 않는다.

- 선택 학과는 기기에 저장되며 학과 조회 시 학과 코드가 API에 전달된다.
- 제목 검색어·페이지·날짜·게시글·파일 ID가 API 조회에 쓰인다. 서버 URL·오류 로그에 남는 범위를 확인한다.
- 학교 이미지와 원본 링크를 열 때 학교 서버 또는 외부 사이트에 연결될 수 있다.
- Azure IP 처리·IP 기반 위치 유추·접속 및 진단 로그 설정을 확인한다. Microsoft 기본 IP 마스킹 여부와 실제 서비스 설정은 구분한다.
- 문의 이메일·첨부 자료, Android 시스템 및 웹브라우저에서 처리되는 데이터도 실제 흐름에 맞춰 검토한다.
- 광고 식별자·연락처·위치 권한·카메라·마이크 접근은 앱 소스에서 사용하지 않는다. 필요한 새 SDK를 추가하면 선언과 방침을 다시 검토한다.

공식 기준: [데이터 보안](https://support.google.com/googleplay/android-developer/answer/10787469?hl=ko), [개인정보처리방침](https://support.google.com/googleplay/android-developer/answer/9859455?hl=ko).

## 3. 라이선스 고지 유지

실제 releaseRuntimeClasspath 아티팩트 64개를 라이브러리 60개로 중복 제거해 POM 라이선스와 배포 파일 내부의 LICENSE/NOTICE를 확인했다. Apache 2.0 전문과 OkHttp Public Suffix List의 MPL 2.0 전문·원래 NOTICE를 포함한다. 정확히 앱에 포함된 도메인 규칙에서 복원한 편집 가능한 텍스트도 함께 제공한다. 앱 전체에 MPL을 적용하거나 본인 코드에 새 라이선스를 부여한 것은 아니다.

의존성이 바뀌면 다음을 실행하고 변경된 라이선스를 검토한다.

```powershell
.\gradlew.bat :app:exportReleaseDependencies --no-configuration-cache
python scripts/generate-oss-notices.py
python scripts/generate-oss-notices.py --check
```

알려지지 않은 라이선스는 자동으로 Apache로 처리하지 않고 생성 단계에서 중단한다. 버전 관리에는 고지·라이선스·공개 부속 데이터만 포함하며 Gradle 캐시의 개인 경로는 포함하지 않는다.

## 4. AAB와 앱 서명

```powershell
.\scripts\build-release.ps1
```

현재 산출물은 `release/DongyangCampus-1.1.0.aab`, 직접 설치용 APK 및 `SHA256SUMS.txt`다. 기존 `.signing/`의 전용 키를 재사용하며 공개 저장소나 CI에 키·비밀번호를 업로드하지 않는다. 스토어 후보 AAB는 JAR 서명을 검증하고 APK는 SDK 도구로 서명·디버깅 비활성화·target 36을 확인한다.

최초 Play 등록 때 Play App Signing의 앱 서명 키·업로드 키 역할을 정해야 한다. 현재 키로 서명한 APK를 이미 공유한 경우, Play가 별도의 앱 서명 키를 생성하면 같은 패키지의 기존 설치본을 바로 업데이트하지 못할 수 있다. 기존 설치본과의 연속 업데이트가 필요하면 현재 앱 서명 키 활용 절차를 먼저 검토한다. 키를 업로드하거나 약관에 동의하는 최종 절차는 운영자가 직접 수행한다.

공식 안내: [Play App Signing](https://developer.android.com/studio/publish/app-signing), [App Bundle](https://developer.android.com/guide/app-bundle).

## 5. 스토어 등록과 외부 확인

- 앱 식별자가 Play에서 사용 가능한지 최초 등록 전에 확인한다. 패키지명을 바꾸면 기존 APK와 다른 앱이 된다.
- 학교 이름·로고·공지 본문·이미지·첨부파일의 재이용 범위를 확인한다. 비공식 표기만으로 이용허락이 확보되는 것은 아니다.
- 앱 설명·512px 아이콘·스크린샷·그래픽·지원 이메일·콘텐츠 등급·타겟 연령·광고 여부·앱 액세스 안내를 준비한다.
- 개발자 계정 유형에 따른 신원 확인·비공개 테스트·프로덕션 접근 승인을 진행한다. 새 개인 계정의 12명/연속 14일 요건은 [최신 공식 안내](https://support.google.com/googleplay/android-developer/answer/14151465?hl=ko)를 확인한다.
- 학생 구독의 잔여 크레딧·기간, 기존 서비스 스케일·사용량 알림을 점검한다. 로컬 요청 제한은 구독 전체의 지출 상한이 아니다.

실제 스토어 제출·승인, Azure 운영 배포, 실제 휴대폰 테스트를 코드 빌드 결과와 혼동하지 않는다.
