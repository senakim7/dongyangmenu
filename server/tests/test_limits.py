from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
from threading import BoundedSemaphore
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import limits
import school
from service import handle


class LimitTests(unittest.TestCase):
    def test_sliding_window_expires_and_returns_retry_after(self):
        now = [100.0]
        budget = limits.WindowBudget(2, clock=lambda: now[0])
        budget.check(); budget.check()
        now[0] += 0.2
        with self.assertRaises(limits.RateLimited) as caught:
            budget.check()
        self.assertEqual(caught.exception.retry_after, 60)
        now[0] = 160
        budget.check()
        self.assertEqual(len(budget.entries), 1)

    def test_budget_is_atomic_under_concurrent_requests(self):
        budget = limits.WindowBudget(3, clock=lambda: 1)
        def request(_):
            try:
                budget.check()
                return True
            except limits.RateLimited:
                return False
        with ThreadPoolExecutor(max_workers=10) as pool:
            self.assertEqual(sum(pool.map(request, range(30))), 3)
        self.assertEqual(len(budget.entries), 3)

    def test_api_429_is_json_with_retry_header_and_no_crawl(self):
        budget = limits.WindowBudget(1, clock=lambda: 1)
        budget.check()
        with patch.object(limits, 'api_budget', budget), patch('service.notices') as crawl:
            status, headers, body = handle('/api/NoticePage', {})
            self.assertEqual(status, 429)
            self.assertEqual(headers['Retry-After'], '60')
            self.assertEqual(headers['Cache-Control'], 'no-store')
            self.assertEqual(json.loads(body)['retry_after'], 60)
            crawl.assert_not_called()
            self.assertEqual(handle('/api/app', {})[0], 200)

    def test_two_downloads_allowed_and_third_rejected_then_slot_released(self):
        with patch.object(limits, 'download_slots', BoundedSemaphore(2)), patch.object(limits, 'download_budget', limits.WindowBudget(12)):
            with ExitStack() as stack:
                stack.enter_context(limits.download_request())
                stack.enter_context(limits.download_request())
                with self.assertRaises(limits.RateLimited):
                    with limits.download_request():
                        self.fail('Third concurrent download must be rejected')
            with limits.download_request():
                pass

    def test_download_slot_released_when_budget_or_loader_raises(self):
        budget = limits.WindowBudget(1)
        with patch.object(limits, 'download_slots', BoundedSemaphore(1)) as slots, patch.object(limits, 'download_budget', budget):
            with self.assertRaises(ValueError):
                with limits.download_request():
                    raise ValueError('failed file')
            with self.assertRaises(limits.RateLimited):
                with limits.download_request():
                    pass
            self.assertTrue(slots.acquire(blocking=False))
            slots.release()

    def test_download_limit_rejects_before_attachment_fetch(self):
        budget = limits.WindowBudget(1)
        budget.check()
        with patch.object(limits, 'download_budget', budget), patch('service.attachment') as download:
            status, headers, _ = handle('/api/DownloadAttachment', {'article': '/bbs/dmu/677/1/artclView.do', 'file_id': '2'})
            self.assertEqual(status, 429)
            self.assertIn('Retry-After', headers)
            download.assert_not_called()

    @staticmethod
    def response(status):
        response = MagicMock()
        response.__enter__.return_value = response
        response.status_code = status
        response.headers = {}
        response.iter_content.return_value = [b'ok']
        response.url = school.ORIGIN
        return response

    def test_each_retry_consumes_upstream_budget(self):
        with patch.object(limits, 'upstream_budget', limits.WindowBudget(1)), patch.object(school.requests, 'Session') as session, patch.object(school.time, 'sleep'):
            get = session.return_value.__enter__.return_value.get
            get.side_effect = [self.response(503), self.response(200)]
            with self.assertRaises(limits.RateLimited):
                school.fetch(school.ORIGIN)
            self.assertEqual(get.call_count, 1)

    def test_school_429_is_not_retried(self):
        with patch.object(limits, 'upstream_budget', limits.WindowBudget(30)), patch.object(school.requests, 'Session') as session:
            get = session.return_value.__enter__.return_value.get
            get.return_value = self.response(429)
            get.return_value.headers = {'Retry-After': '120'}
            with self.assertRaises(limits.RateLimited) as caught:
                school.fetch(school.ORIGIN)
            self.assertEqual(caught.exception.retry_after, 120)
            # A different caller is also blocked before another network request.
            with self.assertRaises(limits.RateLimited):
                school.fetch(school.ORIGIN + '/another-page')
            self.assertEqual(get.call_count, 1)

    def test_school_cooldown_expires(self):
        now = [100.0]
        budget = limits.WindowBudget(30, clock=lambda: now[0])
        budget.pause(120)
        now[0] = 150
        with self.assertRaises(limits.RateLimited) as caught:
            budget.check()
        self.assertEqual(caught.exception.retry_after, 70)
        now[0] = 220
        budget.check()

    def test_redirect_hop_also_consumes_upstream_budget(self):
        redirect = self.response(302)
        redirect.headers = {'Location': school.ORIGIN + '/next'}
        with patch.object(limits, 'upstream_budget', limits.WindowBudget(1)), patch.object(school.requests, 'Session') as session:
            get = session.return_value.__enter__.return_value.get
            get.return_value = redirect
            with self.assertRaises(limits.RateLimited):
                school.fetch(school.ORIGIN)
            self.assertEqual(get.call_count, 1)

    def test_unused_department_does_not_bypass_school_cache(self):
        html = (Path(__file__).parent / 'fixtures/school.html').read_text(encoding='utf-8')
        with patch.object(school, 'cache', school.BoundedCache()), patch.object(school, 'fetch', return_value=html) as fetch:
            school.notices('school', '', 1, '')
            school.notices('school', 'random-input', 1, '')
            self.assertEqual(fetch.call_count, 1)

    def test_same_menu_week_reuses_one_upstream_response(self):
        today = school.datetime.now(school.timezone(school.timedelta(hours=9))).date()
        monday = today - school.timedelta(days=today.weekday())
        html = (Path(__file__).parent / 'fixtures/menu.html').read_text(encoding='utf-8')
        with patch.object(school, 'cache', school.BoundedCache()), patch.object(school, 'fetch', return_value=html) as fetch:
            school.menus(monday.isoformat())
            school.menus((monday + school.timedelta(days=1)).isoformat())
            school.menus()
            self.assertEqual(fetch.call_count, 1)


if __name__ == '__main__':
    unittest.main()
