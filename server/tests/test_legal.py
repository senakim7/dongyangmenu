import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'server'))
sys.path.insert(0, str(ROOT / 'scripts'))
from service import handle
import limits


class LegalTests(unittest.TestCase):
    def test_public_legal_routes_are_offline_documents_with_matching_csp(self):
        for path in ['/api/privacy', '/api/privacy/', '/api/licenses']:
            with patch.object(limits.api_budget, 'check', side_effect=AssertionError('Static legal pages must not consume the API budget')):
                status, headers, body = handle(path, {})
            self.assertEqual(status, 200)
            self.assertIn('text/html', headers['Content-Type'])
            soup = BeautifulSoup(body, 'html.parser')
            self.assertFalse(soup.select('script, iframe, img, form'))
            self.assertIn('djkcookie3800@gmail.com', soup.get_text())
            style = soup.find('style').string
            digest = base64.b64encode(hashlib.sha256(style.encode()).digest()).decode()
            self.assertIn("'sha256-" + digest + "'", headers['Content-Security-Policy'])
            self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])

    def test_private_config_and_arbitrary_asset_paths_are_not_public_routes(self):
        for path in ['/api/privacy-config.json', '/api/licenses.json', '/api/legal/../school.py']:
            self.assertEqual(handle(path, {})[0], 404)

    def test_unverified_azure_values_are_not_fabricated_in_privacy_notice(self):
        spec = importlib.util.spec_from_file_location('privacy_generator', ROOT / 'scripts/generate-privacy.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        config = json.loads((ROOT / 'server/legal/privacy-config.json').read_text(encoding='utf8'))
        config.update(azure_settings_verified=False, azure_region=None, azure_log_retention_days=None)
        rendered = module.render(config)
        self.assertIn('출시 전 검토 중인 방침', rendered)
        self.assertNotIn('한국 중부', rendered)
        self.assertNotIn('로그 보관기간: <strong>30일', rendered)

    def test_oss_notices_include_embedded_mpl_notice_and_full_license_texts(self):
        data = json.loads((ROOT / 'server/legal/licenses.json').read_text(encoding='utf8'))
        ids = [r['coordinate'] for r in data['components']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreater(len(ids), 50)
        okhttp = next(r for r in data['components'] if r['coordinate'].startswith('com.squareup.okhttp3:okhttp:'))
        self.assertTrue(any('Mozilla Public License' in n['text'] for n in okhttp['notices']))
        html = (ROOT / 'server/legal/licenses.html').read_text(encoding='utf8')
        self.assertIn('Mozilla Public License', html)
        self.assertIn('Apache License', html)
        self.assertIn('도메인 목록 소스 보기', html)
        self.assertTrue((ROOT / 'server/legal/third-party/public-suffix-list.txt').stat().st_size > 10000)


if __name__ == '__main__':
    unittest.main()
