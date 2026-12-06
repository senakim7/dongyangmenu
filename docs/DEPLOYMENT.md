# Azure 배포 안내

배포 대상은 기존 Azure Functions 앱 `dongyangmenu-2026`입니다. Android와 웹이 같은 API를 사용하고, 웹 정적 파일도 이 Function App에서 제공합니다.

## VS Code에서 배포

1. VS Code의 **File → Open Folder…**에서 저장소의 **`server` 폴더**를 엽니다. `Azure-Server.code-workspace`를 **Open Workspace from File…**로 열어도 됩니다.
2. 파일 목록 최상위에 `host.json`, `function_app.py`, `requirements.txt`가 보이는지 확인합니다.
3. Azure 확장에서 기존 계정과 `Azure for Students` 구독을 선택합니다.
4. **Workspace → Local Project server**를 우클릭하고 **Deploy to Azure…**를 선택합니다.
5. 기존 **dongyangmenu-2026**을 선택하고 배포 확인을 진행합니다.

명령 팔레트의 **Azure Functions: Deploy to Function App** 명령도 사용할 수 있습니다. `server/.vscode/settings.json`은 Python v2 모델, Functions Runtime 4와 원격 빌드를 지정합니다.

### 자주 발생하는 폴더 오류

| 오류 | 확인할 사항 |
|---|---|
| `No azure function project root could be found` / `missing host.json` | 열린 폴더가 `server/`인지 확인합니다. `host.json`을 새로 만들 필요는 없습니다. |
| `server is not part of an open workspace` | 파일만 열지 말고 `server/` 폴더 자체를 작업 영역으로 엽니다. |
| `Local Project server`가 보이지 않음 | 폴더를 연 뒤 Azure 확장을 다시 열고 로컬 Workspace 인식을 확인합니다. |

`app/build/` 아래의 파일은 Android 빌드 생성물입니다. Azure 배포 폴더로 선택하지 않습니다.

## CLI 배포

Azure 로그인과 기존 앱의 배포 권한, Core Tools 4가 준비된 환경에서 실행합니다.

```sh
cd server
func azure functionapp publish dongyangmenu-2026 --build remote
```

원격 빌드가 `server/requirements.txt`의 Python 패키지를 설치합니다. 운영 Python 버전과 Function App의 환경변수·Storage 설정은 기존 값을 유지합니다. `local.settings.json`과 로컬 가상환경은 배포 대상에서 제외됩니다.

## 배포 후 확인

- 웹 화면: `https://dongyangmenu-2026.azurewebsites.net/api/app`
- 새 공지 API: `/api/NoticePage?kind=school&page=2`
- 학과 공지: `/api/NoticePage?kind=department&dept_code=CSE&page=2`
- 식단: `/api/MenuPage`
- 기존 앱 API: `/api/GetSchoolNotice`, `/api/GetDeptNotice?dept_code=CSE`, `/api/GetSchoolMenu`

구형 API는 기본 호출 시 기존 JSON 배열을 유지합니다. 웹에서 1→2페이지 이동·검색·상세·첨부파일을 확인한 뒤 Android 앱에서도 확인합니다. 배포 전 패키지나 이전 정상 커밋을 확보해 되돌릴 수 있도록 합니다.

## GitHub Actions와 운영 배포

`.github/workflows/ci.yml`은 다음 작업만 자동 실행합니다.

- fixture 기반 서버 테스트와 Azure 함수 인덱싱
- 웹 JavaScript 문법 검사
- Android debug 및 release 빌드·단위 테스트·Lint (CI의 release는 키 없는 unsigned 빌드)
- APK와 Android 검증 보고서의 Actions Artifact 업로드

Azure 자동 배포는 연결하지 않았고 Azure 자격 증명을 GitHub에 저장하지 않았습니다. GitHub에서 CI가 성공해도 운영 Azure 코드가 자동 변경되지는 않습니다. 현재 구성에서는 위 VS Code 또는 CLI 절차로 배포합니다.

호스팅 플랜 SKU, 리소스 그룹, Azure Portal Deployment Center의 별도 연결 여부는 관리 계정에서 확인해야 합니다.

## 요청 남용 방어

`server/limits.py`는 Python worker별 동적 API 180회/분, 학교 원본 요청 30회/분, 다운로드 12회/분 및 동시 다운로드 2건을 제한합니다. 원본 재시도와 리다이렉트도 요청 수에 포함됩니다. 제한을 넘으면 HTTP 429와 `Retry-After`를 반환합니다. `host.json`은 host별 HTTP 실행 8건·대기 포함 16건과 동적 스로틀을 설정합니다.

한도는 모든 사용자가 공유하고, 프로세스 재시작 때 초기화되며 worker·인스턴스 수에 따라 합계가 늘어납니다. 구독 전체의 과금 상한으로 간주하지 마세요. 이 코드가 운영에 적용되려면 server 폴더를 다시 배포해야 합니다. 한도·설치 및 서명 키 백업 안내는 [RELEASE.md](RELEASE.md)를 확인하세요.
