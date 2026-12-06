import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import school
from service import handle

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name):
    return (FIXTURES / f"{name}.html").read_text(encoding="utf-8")


class SchoolTests(unittest.TestCase):
    def test_school_pagination_and_id_deduplication(self):
        result = school.parse_notices(fixture("school"), 1)
        self.assertGreater(result["total_pages"], 1)
        self.assertEqual(len({i["id"] for i in result["items"]}), len(result["items"]))
        self.assertTrue(result["has_next"])
        self.assertFalse(result["has_previous"])
        self.assertEqual(result["total_count"], 9)
        self.assertTrue(result["items"][0]["is_pinned"])

    def test_department_javascript_links(self):
        result = school.parse_notices(fixture("dept"), 1)
        self.assertEqual(result["total_pages"], 2)
        self.assertIsNone(result["total_count"])
        self.assertTrue(result["items"][0]["link"].startswith(school.ORIGIN + "/combBbs/demo/84/"))

    def test_normal_posts_are_newest_first(self):
        items = [i for i in school.parse_notices(fixture("school"), 1)["items"] if not i["is_pinned"]]
        self.assertEqual([i["date"] for i in items], sorted([i["date"] for i in items], reverse=True))

    def test_title_search_filters_unrelated_pinned(self):
        items = school.parse_notices(fixture("school"), 1, "장학")["items"]
        self.assertTrue(items)
        self.assertTrue(all("장학" in i["title"] for i in items))

    def test_same_title_different_ids_survive(self):
        result = school.parse_notices(fixture("school"), 1, "장학")
        self.assertEqual({item["id"] for item in result["items"]}, {"900002", "900003"})

    def test_repeated_first_page_rejected(self):
        with self.assertRaises(school.SchoolError):
            school.parse_notices(fixture("school"), 2)

    def test_last_page_disables_next(self):
        html = fixture("school").replace('class="_curPage">1<', 'class="_curPage">3<')
        result = school.parse_notices(html, 3)
        self.assertFalse(result["has_next"])
        self.assertTrue(result["has_previous"])

    def test_out_of_bounds(self):
        with self.assertRaises(school.SchoolError) as caught:
            school.parse_notices(fixture("school"), 4)
        self.assertEqual(caught.exception.status, 404)

    def test_broken_source_is_error_not_empty_success(self):
        with self.assertRaises(school.SchoolError):
            school.parse_notices("<html>School unavailable</html>", 1)

    def test_empty_results_are_valid(self):
        html = '<table><tbody><tr><td>게시글이 없습니다.</td></tr></tbody></table><span class="_curPage">1</span><span class="_totPage">0</span>'
        result = school.parse_notices(html, 1)
        self.assertEqual(result["items"], [])
        self.assertFalse(result["has_next"])

    def test_search_uses_source_parameters(self):
        with patch.object(school, "cache", school.BoundedCache()), patch.object(school, "fetch", return_value=fixture("dept")) as fetch:
            school.notices("department", "CSE", 1, "PCCE")
            self.assertEqual(fetch.call_args.args[1], {"page": 1, "findType": "sj", "findWord": "PCCE"})

    def test_invalid_department_and_page(self):
        for args in [("department", "UNKNOWN", 1), ("school", "", 0), ("no-board", "", 1)]:
            with self.assertRaises(school.SchoolError):
                school.notices(*args)

    def test_html_sanitizer_preserves_semantics_and_wraps_tables(self):
        html = '<p onclick="evil()" style="width:1000px">Hello <b>bold</b><a href="/page">link</a></p><table width="1200"><tr><td colspan="2">cell</td></tr></table><img src="/image.jpg" onerror="evil()">'
        result = school.sanitize_html(html, school.ORIGIN)
        self.assertIn('<b>bold</b>', result)
        self.assertIn('class="table-scroll"', result)
        self.assertIn('colspan="2"', result)
        self.assertIn(school.ORIGIN + '/image.jpg', result)
        for bad in ['onclick', 'onerror', 'style=', 'width=']:
            self.assertNotIn(bad, result)

    def test_script_svg_math_form_and_javascript_removed(self):
        result = school.sanitize_html('<script>evil()</script><svg onload="evil()"></svg><math><mtext>bad</mtext></math><form><input></form><a href="javascript:evil()">text</a><iframe src="https://evil.test"></iframe>', school.ORIGIN)
        for bad in ['script', 'javascript:', '<svg', '<math', '<form', '<iframe', 'evil()']:
            self.assertNotIn(bad, result)

    def test_external_images_removed_and_links_preserved(self):
        result = school.sanitize_html('<img src="https://evil.test/a"><a href="https://example.org">reference</a>', school.ORIGIN)
        self.assertNotIn('<img', result)
        self.assertIn('rel="noopener noreferrer"', result)

    def test_detail_attachment_ids_and_korean_names(self):
        result = school.parse_detail(fixture("detail"), school.ORIGIN + '/bbs/demo/900/900003/artclView.do')
        self.assertEqual(len(result["attachments"]), 3)
        self.assertEqual(result["attachments"][0]["id"], '901001')
        self.assertIn('장학', result["attachments"][0]["name"])
        self.assertIn('장학', result["title"])

    def test_download_uses_article_membership_and_utf8_name(self):
        data = school.parse_detail(fixture("detail"), school.ORIGIN + '/bbs/demo/900/900003/artclView.do')
        with patch.object(school, 'detail', return_value=data), patch.object(school, 'fetch', return_value=(b'%PDF-1.6 data', {'Content-Type':'application/pdf'})):
            body, headers = school.attachment('/bbs/demo/900/900003/artclView.do', '901001')
            self.assertTrue(body.startswith(b'%PDF-'))
            self.assertIn("filename*=UTF-8''%", headers['Content-Disposition'])
            self.assertEqual(headers['Content-Length'], str(len(body)))
            with self.assertRaises(school.SchoolError):
                school.attachment('/bbs/demo/900/900003/artclView.do', '999999')

    def test_download_rejects_login_html_and_invalid_pdf(self):
        data = school.parse_detail(fixture("detail"), school.ORIGIN + '/bbs/demo/900/900003/artclView.do')
        for body, mime in [(b'<html>Login</html>', 'text/html'), (b'error', 'application/pdf'), (b'', 'application/pdf')]:
            with patch.object(school, 'detail', return_value=data), patch.object(school, 'fetch', return_value=(body, {'Content-Type':mime})):
                with self.assertRaises(school.SchoolError):
                    school.attachment('/bbs/demo/900/900003/artclView.do', '901001')

    def test_other_document_types_and_signatures(self):
        for kind, signature in [('HWP', bytes.fromhex('D0CF11E0A1B11AE1')), ('HWPX', b'PK'), ('DOCX', b'PK'), ('XLSX', b'PK'), ('ZIP', b'PK')]:
            data = {'source_url':school.ORIGIN, 'attachments':[{'id':'1', 'type':kind, 'name':'한글 문서.'+kind.lower(), 'source_url':school.ORIGIN+'/bbs/dmu/677/1/download.do'}]}
            with patch.object(school, 'detail', return_value=data), patch.object(school, 'fetch', return_value=(signature+b'data', {'Content-Type':'application/octet-stream'})):
                body, headers = school.attachment('/bbs/demo/900/900003/artclView.do', '1')
                self.assertTrue(body.startswith(signature))
                self.assertIn("filename*=UTF-8''", headers['Content-Disposition'])
            with patch.object(school, 'detail', return_value=data), patch.object(school, 'fetch', return_value=(b'error json', {'Content-Type':'application/json'})):
                with self.assertRaises(school.SchoolError):
                    school.attachment('/bbs/demo/900/900003/artclView.do', '1')

    def test_url_allowlist_blocks_ssrf(self):
        for url in ['http://www.dongyang.ac.kr/', 'https://127.0.0.1/', 'https://169.254.169.254/', 'https://www.dongyang.ac.kr.evil.test/', 'https://www.dongyang.ac.kr:8080/', 'https://user@www.dongyang.ac.kr/']:
            with self.assertRaises(school.SchoolError):
                school.school_url(url)

    def test_arbitrary_school_path_cannot_be_proxied(self):
        for path in ['/admin', '/bbs/dmu/677/901001/download.do', 'https://evil.test/bbs/dmu/677/1/artclView.do']:
            with self.assertRaises(school.SchoolError):
                school.article_url(path)

    def test_redirect_rejected_before_second_request(self):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value = response
        response.status_code = 302
        response.url = school.ORIGIN
        response.headers = {'Location':'https://169.254.169.254/latest/meta-data/'}
        with patch.object(school.requests, 'Session') as session:
            session.return_value.__enter__.return_value.get.return_value = response
            with self.assertRaises(school.SchoolError):
                school.fetch(school.ORIGIN)
            self.assertEqual(session.return_value.__enter__.return_value.get.call_count, 1)

    def test_cache_ttl_and_bound(self):
        cache = school.BoundedCache(2)
        load = unittest.mock.Mock(return_value=42)
        cache.get('a', 120, load); cache.get('a', 120, load)
        self.assertEqual(load.call_count, 1)
        cache.get('a', -1, load)
        self.assertEqual(load.call_count, 2)
        cache.get('b', 120, load); cache.get('c', 120, load)
        self.assertNotIn('a', cache.entries)

    def test_menu_has_real_dates_not_guessed_weekdays(self):
        result = school.parse_menu(fixture('menu'))
        self.assertEqual(len(result['items']), 5)
        self.assertEqual(result['items'][0]['date'], '2026-12-07')
        self.assertNotEqual(result['items'][0]['menu'], '')

    def test_menu_does_not_invent_meals(self):
        result = school.parse_menu(fixture('menu').replace('[점심]', ''))
        self.assertTrue(all(i['meal'] is None for i in result['items']))

    def test_invalid_menu_date(self):
        with self.assertRaises(school.SchoolError):
            school.menus('2026-99-99')

    def test_api_legacy_shape_and_new_shape(self):
        sample = {'items':[], 'page':1}
        with patch('service.notices', return_value=sample):
            self.assertEqual(json.loads(handle('/api/GetSchoolNotice', {})[2]), [])
            self.assertEqual(json.loads(handle('/api/GetSchoolNotice', {'page':'1'})[2]), sample)
            self.assertEqual(json.loads(handle('/api/NoticePage', {})[2]), sample)

    def test_bad_api_page_is_400(self):
        self.assertEqual(handle('/api/NoticePage', {'page':'bad'})[0], 400)

    def test_static_path_traversal_blocked(self):
        self.assertEqual(handle('/api/assets/../school.py', {})[0], 404)

    def test_web_security_headers(self):
        status, headers, body = handle('/api/app', {})
        self.assertEqual(status, 200)
        self.assertIn("script-src 'self'", headers['Content-Security-Policy'])
        self.assertIn(b'lang="ko"', body)


if __name__ == '__main__':
    unittest.main()
