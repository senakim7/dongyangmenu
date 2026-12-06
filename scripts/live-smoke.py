"""Explicit live school requests: run once after parser changes, never on a timer."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'server'))
import school

ROOT = Path(__file__).resolve().parents[1]
arguments = argparse.ArgumentParser(description=__doc__)
arguments.add_argument('--school-article', required=True, type=school.article_url, help='Published school notice with a PDF attachment')
arguments.add_argument('--department-article', required=True, type=school.article_url, help='Published department notice with an HWP attachment')
args = arguments.parse_args()
report = {}
for kind, dept in [('school', ''), ('department', 'CSE')]:
    first = school.notices(kind, dept)
    second = school.notices(kind, dept, 2)
    normal = lambda page: {i['id'] for i in page['items'] if not i['is_pinned']}
    assert normal(first).isdisjoint(normal(second)), 'Repeated first-page items!'
    last = school.notices(kind, dept, first['total_pages'])
    before_last = school.notices(kind, dept, first['total_pages'] - 1)
    assert not last['has_next'] and last['has_previous'] and before_last['has_next']
    query = '장학' if kind == 'school' else 'PCCE'
    found = school.notices(kind, dept, 1, query)
    assert found['items'] and all(query in i['title'] for i in found['items'])
    report[kind] = {'pages':first['total_pages'], 'first_second_distinct':True,
                    'last_previous_verified':True,'query':query,'search_items':len(found['items'])}
article = args.school_article
data = school.detail(article)
folder = Path(__file__).resolve().parents[1] / 'server/downloads'
folder.mkdir(exist_ok=True)
downloaded = []
file = next(f for f in data['attachments'] if f['type'] == 'PDF')
body, headers = school.attachment(article, file['id'])
output = folder / file['name']
output.write_bytes(body)
assert output.read_bytes().startswith(b'%PDF-')
assert "filename*=UTF-8''" in headers['Content-Disposition']
downloaded.append({'name':file['name'], 'bytes':len(body), 'path':output.relative_to(ROOT).as_posix()})
dept_article = args.department_article
dept_detail = school.detail(dept_article)
hwp = next(f for f in dept_detail['attachments'] if f['type'] == 'HWP')
body, headers = school.attachment(dept_article, hwp['id'])
output = folder / hwp['name']
output.write_bytes(body)
assert body.startswith(bytes.fromhex('D0CF11E0A1B11AE1'))
downloaded.append({'name':hwp['name'], 'bytes':len(body), 'signature':body[:8].hex(), 'path':output.relative_to(ROOT).as_posix()})
report['downloads'] = downloaded
menu = school.menus(school.datetime.now(school.timezone(school.timedelta(hours=9))).date().isoformat())
assert len(menu['items']) == 5
report['menu'] = {'first_date':menu['items'][0]['date'],'days':len(menu['items'])}
out = folder / 'live-test-results.json'
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
