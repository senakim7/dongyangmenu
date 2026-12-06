"""Render the privacy notice from explicit, reviewable operator settings.

Unknown Azure region/retention are visibly marked as requiring review, never
replaced with an assumed default. --check verifies the checked-in HTML.
"""
import argparse
from html import escape
import json
from pathlib import Path
from legal_documents import page

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'server/legal'


def render(config):
    email = escape(config['contact_email'])
    operator = escape(config['operator'])
    days = config['azure_log_retention_days']
    reviewed = bool(config['azure_settings_verified'] and config['azure_region'] and type(days) is int and days >= 0)
    region = escape(config['azure_region']) if reviewed else '출시 전 Azure 관리 화면에서 확인 후 확정'
    retention = ('운영 로그를 저장하지 않음' if days == 0 else f"{days}일") if reviewed else '출시 전 Azure 관리 화면에서 확인 후 확정'
    review = '' if reviewed else '<aside class="review" role="note"><strong>출시 전 검토 중인 방침입니다.</strong><br>운영 서버의 처리 지역과 로그 보관기간이 아직 확인되지 않았습니다. 이 두 항목을 확정한 뒤 정식 스토어에 제출합니다.</aside>'
    return page('개인정보처리방침', f'''<p class="muted">최종 수정: {escape(config['updated_at'])} · 운영자: {operator}</p>{review}
<p>동양 캠퍼스는 학교의 공개 공지와 식단을 모아 보여 주는 비공식 학생 제작 앱입니다. 이 방침은 Android 앱과 같은 운영자가 제공하는 웹 화면·API에 적용됩니다.</p>
<h2>1. 처리하는 정보와 목적</h2>
<div class="table-wrap"><table><thead><tr><th>정보</th><th>처리 방식과 목적</th></tr></thead><tbody>
<tr><td>선택한 학과·공개 공지 캐시</td><td>학과 선택과 공개 공지 데이터는 기기에 저장해 맞춤 조회와 화면 표시를 돕습니다. 학과 공지를 요청하면 해당 학과 코드가 서버로 전송됩니다.</td></tr>
<tr><td>조회 요청</td><td>검색어, 페이지, 선택 날짜, 게시글·파일 ID를 서버로 보내 요청한 공개 정보를 제공합니다. 검색어에 개인 정보나 비밀번호를 입력하지 마세요.</td></tr>
<tr><td>기술 접속 정보</td><td>서비스 통신 중 IP 주소와 요청 시간·경로·응답 상태 등 기술 정보가 Azure 인프라에서 처리될 수 있습니다. 서버 로그·모니터링의 실제 수집 및 보관 설정은 아래 운영 환경 검토 항목을 따릅니다.</td></tr>
<tr><td>이메일 문의</td><td>직접 문의를 보낸 경우 회신 이메일 주소, 문의 내용과 사용자가 첨부한 자료를 답변·오류 해결에 사용합니다. 문의는 사용자의 메일 앱을 통해 전송됩니다.</td></tr>
</tbody></table></div>
<p>앱은 계정을 만들거나 학번·학교 비밀번호·주민등록번호를 요구하지 않습니다. 앱에 광고·행동 분석·광고 식별자 수집 SDK를 넣지 않았습니다. 위치·연락처·카메라·마이크 권한을 요청하지 않습니다.</p>
<h2>2. 보관기간과 삭제</h2><ul>
<li>기기 내 설정·캐시는 앱을 삭제하거나 Android 설정에서 앱 저장공간의 데이터를 삭제해 제거할 수 있습니다. 앱의 백업 규칙은 설정·캐시를 클라우드 자동 백업 및 기기 간 이전에서 제외합니다. 웹의 학과·테마 설정은 브라우저 저장소에 유지되며, 브라우저에서 해당 사이트 데이터를 삭제해 제거할 수 있습니다.</li>
<li>다운로드 버튼으로 저장한 첨부파일은 사용자가 관리하는 다운로드 폴더에 남을 수 있습니다. 파일 앱에서 직접 삭제할 수 있습니다.</li>
<li>서버는 검색어 등 조회 조건과 공개 조회 결과를 최대 128개 항목의 프로세스 메모리 캐시에 보관합니다. 목록 2분, 본문 5분, 식단 10분 동안 결과를 재사용하며, 항목은 같은 조건의 재조회·용량 초과에 따른 교체·서버 재시작 시 제거됩니다. 이 유효기간이 만료 즉시 삭제되는 시점을 뜻하지는 않습니다. 사용자 계정 데이터베이스는 운영하지 않습니다.</li>
<li>문의 이메일은 처리 완료 후 {int(config['support_retention_days'])}일 이내 삭제하는 운영 방침을 적용합니다. 법령상 보존 의무가 발생한 자료는 해당 의무 범위에서 보관합니다.</li>
<li>Azure 운영 로그 보관기간: <strong>{retention}</strong>. 이를 확인하기 전에는 수집 없음 또는 자동 삭제 기간을 확정해 안내하지 않습니다.</li></ul>
<h2>3. 외부 서비스와 국외 처리</h2>
<p>서버 운영에는 Microsoft Azure를 이용합니다. 처리 지역: <strong>{region}</strong>. 운영자는 Azure의 실제 처리 위치·수집 항목·보관기간을 확인해 이 방침과 스토어 데이터 보안 선언에 반영합니다. 국외 처리가 확인되면 해당 지역·수탁자·목적·보관 조건을 안내합니다.</p>
<p>공개 공지의 이미지를 표시하거나 원본 게시글·외부 링크를 열면 학교 웹사이트 또는 해당 사이트에 네트워크 접속 정보가 전달될 수 있습니다. 원본 학교 정보 조회는 학교 홈페이지의 정책도 함께 적용됩니다. 문의 이메일은 Gmail 서비스를 통해 처리됩니다.</p>
<p>개인정보를 판매하거나 광고 타겟팅에 사용하지 않습니다. 법령에 따른 의무 또는 별도 안내·동의가 필요한 처리는 해당 절차를 따릅니다.</p>
<h2>4. 이용자의 권리와 문의</h2>
<p>개인정보 처리에 대한 문의, 문의 자료의 열람·정정·삭제 요청은 운영자 {operator}에게 <a href="mailto:{email}">{email}</a>로 보낼 수 있습니다. 계정이 없는 서비스이므로 계정 삭제 절차는 없습니다. 요청 처리에 필요한 최소한의 확인만 진행합니다.</p>
<h2>5. 보호 조치와 변경 안내</h2>
<p>앱과 운영 API 간 통신은 HTTPS를 사용하며, 앱 내부 법적 고지 화면은 오프라인으로 제공됩니다. 운영자는 서명 키와 서버 접근 권한을 관리하고 공개 파일 프록시에 주소·용량·요청 제한을 적용합니다. 서비스의 처리 방식이 바뀌면 방침의 수정일과 내용을 갱신하고 필요한 안내 절차를 진행합니다.</p>
<p><a href="https://dongyangmenu-2026.azurewebsites.net/api/privacy" rel="noopener noreferrer">온라인 개인정보처리방침</a> · <a href="https://privacy.microsoft.com/privacystatement" rel="noopener noreferrer">Microsoft 개인정보처리방침</a></p>''')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    html = render(json.loads((FOLDER / 'privacy-config.json').read_text(encoding='utf-8')))
    output = FOLDER / 'privacy.html'
    if args.check:
        if not output.exists() or output.read_text(encoding='utf-8') != html:
            raise SystemExit('Privacy HTML is stale: run scripts/generate-privacy.py')
    else:
        output.write_text(html, encoding='utf-8')
    print('Privacy notice checked' if args.check else 'Privacy notice generated')
