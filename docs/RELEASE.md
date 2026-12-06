# 동기들에게 공유할 APK 만들기

Windows PowerShell에서 **프로젝트 루트**를 기준으로 실행한다.

```powershell
.\scripts\build-release.ps1
```

JDK 경로를 지정해야 하는 경우:

```powershell
.\scripts\build-release.ps1 -JavaHome 'C:/Program Files/Java/jdk-17'
```

JDK 17, Android SDK 36과 Build Tools 35.0.0이 필요하다. PowerShell 실행 정책으로 차단되면 Android Studio의 터미널에서 조직·PC 정책을 확인한다. 컴퓨터 전체의 실행 정책을 임의로 낮추지 않는다.

## 처음 실행할 때

스크립트는 `.signing/`이 Git에서 제외되어 있는지 확인하고, 현재 Windows 사용자만 접근하도록 폴더 권한을 제한한 뒤 전용 RSA 3072비트 서명 키를 만든다. 비밀번호는 암호학적 난수로 생성하며 명령줄이나 로그에 출력하지 않는다.

- `.signing/dongyang-campus-release.jks`: 앱 업데이트에 계속 사용할 개인 서명 키
- `.signing/release.properties`: 빌드에 필요한 로컬 비밀번호·별칭

**이 폴더 전체를 본인만 접근하는 암호화된 저장소에 백업한다.** APK를 받을 동기들에게 보내는 파일이 아니다. 서명 키와 비밀번호가 유출되면 같은 제작자로 위장한 업데이트를 만들 수 있으며, 키를 잃어버리면 기존 설치본의 업데이트가 어려워진다.

이후 실행에서는 기존 키를 그대로 사용한다. 두 파일 중 하나만 남아 있으면 새 키를 생성하지 않고 중단하므로, 일치하는 백업을 복구한다. `.signing/`을 지운 뒤 새로 생성하는 방식으로 오류를 해결하지 않는다.

## 생성 결과와 공유

스크립트는 release 빌드, release 단위 테스트, Lint를 실행한 뒤 APK 서명과 디버깅 비활성화를 확인한다. 통과하면 다음 파일을 만든다.

- `release/DongyangCampus-1.1.0.apk`: 현재 공유할 설치 파일
- `release/DongyangCampus.apk`: 같은 파일의 고정 이름 복사본
- `release/SHA256SUMS.txt`: 전달한 파일이 같은지 확인할 SHA-256
- `release/RELEASE_INFO.txt`: 버전 및 공개 서명 인증서 지문

**APK 파일만 공유하면 된다.** 저장소 공개 전환은 필요하지 않다. 상대방의 Android 버전은 14 이상이어야 한다. 기존 debug 앱과 서명이 달라 설치가 거절되면 기존 테스트 앱을 삭제한 뒤 새 APK를 설치한다. 삭제하면 선택한 학과 등 기기 내 설정도 초기화된다. release 설치 이후에는 같은 키와 더 높은 `versionCode`로 업데이트한다.

향후 버전을 만들 때 `app/build.gradle.kts`의 `versionCode`와 `versionName`을 올리고 같은 명령을 실행한다. 출력 APK의 파일명은 버전에서 자동으로 정해진다. 공유 경로로부터 다시 내려받은 파일의 SHA-256을 비교하면 전송 중 변조·파일 혼동을 확인할 수 있다.

GitHub Actions의 `DongyangCampus-debug-apk`는 개발 확인용이다. CI는 키가 없는 환경에서도 unsigned release 빌드·테스트를 확인하며, 로컬 개인 서명 키를 GitHub로 전송하지 않는다.

Play 제출용 AAB는 같은 명령에서 `release/DongyangCampus-1.1.0.aab`로 생성합니다. 스토어 제출 전 개인정보처리방침 확정과 서명 계획은 [PLAY_STORE.md](PLAY_STORE.md)를 확인합니다.

## 서버 요청 제한을 운영에 적용하기

APK 생성과 Azure 서버 배포는 별개다. 수정된 `server/`를 기존 Azure Functions 앱 `dongyangmenu-2026`에 배포해야 요청 제한이 적용된다.

1. VS Code에서 프로젝트의 **server 폴더를 연다**. 탐색기 최상위에서 `host.json`이 보여야 한다.
2. 명령 팔레트에서 **Azure Functions: Deploy to Function App...**을 실행한다.
3. 기존 **dongyangmenu-2026**을 선택하고 대상·변경 내용을 확인한 뒤 배포한다.
4. `/api/app`, 공지 다음 페이지, 상세·첨부파일, 식단을 확인한다. 제한 검증을 위해 운영 서버에 대량 요청을 보내지 않는다. 제한 초과 동작은 자동화 테스트에서 검사한다.

새 Azure 서비스나 VM을 만들 필요는 없다. 자세한 기존 배포 과정은 [DEPLOYMENT.md](DEPLOYMENT.md)를 따른다.

### 적용되는 한도

| 구분 | 기본값 | 범위 |
| --- | --- | --- |
| 동적 API | 최근 60초 동안 180회 | Python worker 프로세스별, 모든 사용자 합계 |
| 학교 원본 요청 | 최근 60초 동안 30회 | 같은 프로세스의 재시도·리다이렉트 포함 |
| 파일 다운로드 처리 | 최근 60초 동안 12회, 동시에 2건 | 같은 프로세스의 모든 사용자 합계 |
| 학교 원본 연결 | 동시에 2건 | 같은 프로세스 |
| Azure HTTP 실행·대기 | 실행 8건, 대기 포함 16건 | Functions host 인스턴스의 host.json 설정 |

앱 화면과 정적 CSS·JavaScript는 동적 API 예산에서 제외한다. 캐시 적중은 원본 요청 예산을 사용하지 않는다. 학교 공지의 불필요한 학과 값과 같은 주 식단의 날짜 차이로 캐시가 분리되는 현상도 정리했다.

한도에 도달하면 `429`와 `Retry-After` 초 단위 헤더, 한국어 JSON 안내를 반환한다. 웹은 이 응답을 즉시 자동 재시도하지 않는다. 학교 원본의 429도 자동 재시도하지 않으며 해당 worker의 모든 원본 요청에 대기 시간을 적용한다(원본 Retry-After 정수 초, 기본 60초, 최대 1시간). 일시적인 연결 오류·502·503·504는 한 번만 재시도한다.

이 제한은 프로세스 재시작 때 초기화되고 Azure scale-out 또는 worker 증설 때 각각 생긴다. **Azure 구독 전체의 지출 상한이나 분산 공격 방어를 보장하는 기능은 아니다.** 학교와 공유하는 실제 트래픽을 관찰해 한도를 조절하고, Azure Portal에서 현재 요금제의 스케일 설정·예산 알림·한도를 함께 확인한다. 이번 로컬 작업에서 운영 설정을 변경하지 않았다.
