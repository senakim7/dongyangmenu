# API 안내

로컬 서버와 Azure Functions 모두 `/api` 경로를 사용합니다. 시간은 ISO 8601 UTC로 반환하며 화면에서는 Asia/Seoul로 표시합니다.

## 공지 목록

```text
GET /api/NoticePage?kind=school&page=1&q=장학
GET /api/NoticePage?kind=department&dept_code=CSE&page=1&q=PCCE
```

| 인자 | 설명 |
|---|---|
| `kind` | `school` 또는 `department`, 기본 `school` |
| `dept_code` | 학과 공지 조회 시 필요. `/api/Departments`에서 코드·학과명 확인 |
| `page` | 1부터 시작하는 원본 페이지 번호 |
| `q` | 제목 검색어, 최대 100자 |

```json
{
  "items": [
    {
      "id": "원본 게시글 ID",
      "title": "공지 제목",
      "author": "원본 작성자 또는 부서",
      "date": "2026.10.23",
      "link": "https://www.dongyang.ac.kr/bbs/demo/900/900003/artclView.do",
      "is_pinned": false
    }
  ],
  "page": 1,
  "total_pages": 1,
  "total_count": null,
  "has_previous": false,
  "has_next": false,
  "query": "",
  "updated_at": "2026-10-25T00:00:00+00:00"
}
```

위 값은 형태 설명용 예시입니다. 총 페이지 수는 원본의 `_totPage`를 따르고, 총 게시물 수는 명시적으로 확인할 수 있을 때만 제공합니다. 고정 공지는 일반 공지와 고유 ID로 합치며 같은 게시글을 중복 반환하지 않습니다. 요청한 한 페이지만 수집하고 실제 응답 페이지가 일치하는지 확인합니다.

## 상세

```text
GET /api/NoticeDetail?article=/bbs/demo/900/900003/artclView.do
```

학교의 허용된 게시글 경로를 받습니다. 반환 필드: `title`, `date`, `author`, `source_url`, `html`, `attachments`, `updated_at`.

`html`은 허용된 태그·속성만 보존한 본문입니다. 각 첨부파일은 `id`, `name`, `type`, `size`, `source_url`을 포함합니다. 원본에 크기 정보가 없으면 `size`는 `null`입니다.

## 다운로드

```text
GET /api/DownloadAttachment?article=/bbs/demo/900/900003/artclView.do&file_id=901001
```

파일 ID는 게시글 ID와 다릅니다. 상세 응답에 있는 파일만 요청할 수 있습니다. 임의 URL 입력은 지원하지 않으며, 파일을 요청할 때마다 해당 게시글과의 연결을 확인합니다.

정상 응답은 바이너리와 `Content-Type`, `Content-Length`, UTF-8 `Content-Disposition`을 반환합니다. HTTPS 학교 도메인과 모든 리다이렉트를 검사하고, 인증이 필요한 자료를 우회하지 않습니다. 파일 한도는 25MiB입니다. PDF·HWP·압축 문서의 파일 서명과 HTML 오류 응답을 검사합니다.

## 식단과 학과

```text
GET /api/MenuPage?date=2026-10-25
GET /api/Departments
```

식단 응답에는 `items`, `updated_at`, `source_url`이 있습니다. 식단 항목은 `day`, `date`, `meal`, `menu`로 구성되며 실제 날짜와 식사 구분만 사용합니다. `date`는 선택 인자로 오늘 기준 90일 이내를 지원합니다.

## 기존 API 호환성

| 경로 | 기본 응답 |
|---|---|
| `/api/GetSchoolNotice` | 공지 배열 |
| `/api/GetDeptNotice?dept_code=CSE` | 학과 공지 배열 |
| `/api/GetSchoolMenu` | 식단 배열 |

기존 공지 API에 `page` 또는 `q`를 명시하면 페이지 객체를 반환합니다. 신규 코드는 의미가 명확한 `/api/NoticePage`를 사용하는 것을 권장합니다.

## 오류와 캐시

오류는 `{"error":"사용자에게 표시할 메시지"}`와 HTTP 상태 코드로 반환합니다. 잘못된 입력은 400, 접근 제한은 403, 파일·페이지 범위 초과는 404, 크기 초과는 413, 학교 연결·파싱 실패는 502입니다.

요청 한도·동시 실행 한도를 초과하면 429를 반환합니다. `Retry-After` 헤더와 JSON의 `retry_after`는 재시도까지 기다릴 초입니다. 429 응답은 캐시하지 않으며 즉시 반복 요청하지 않습니다. 기본 한도는 worker 프로세스별 API 180회/60초, 원본 요청 30회/60초, 파일 다운로드 12회/60초·동시 2건입니다. Azure host에도 실행·대기 제한이 있습니다. [제한 범위](RELEASE.md)를 확인하세요.

프로세스 메모리 캐시는 공지 2분, 상세 5분, 식단 10분이며 최대 128개 항목을 보관합니다. 캐시는 Azure 인스턴스별로 동작합니다. `updated_at`은 캐시 데이터의 원본 확인 시점을 나타냅니다.
