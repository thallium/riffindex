import unittest
from unittest.mock import MagicMock, patch
from app import app


def _make_response(status, headers, body=b'private HTML', redirected_from=None):
    response = MagicMock()
    response.status = status
    response.headers = dict(headers)
    response.all_headers.return_value = dict(headers)
    response.body.return_value = body
    response.request = MagicMock()
    response.request.redirected_from = redirected_from
    return response


class DiagnosticsTest(unittest.TestCase):
    @patch('server.sync_playwright')
    def test_upstream_errors(self, sync_playwright):
        for status, headers, reason in [
            (403, {'cf-mitigated': 'challenge'}, 'Cloudflare browser challenge'),
            (403, {'Server': 'cloudflare'}, 'Access denied, cause unspecified'),
            (429, {'Retry-After': '60'}, 'Rate limited'),
            (301, {'Location': 'https://www.metal-archives.com/other'}, 'Unexpected redirect'),
        ]:
            browser = MagicMock()
            page = MagicMock()
            browser.new_page.return_value = page
            headers = dict(headers, **{'Set-Cookie': 'secret'})
            if 300 <= status < 400:
                redirect_req = MagicMock()
                redirect_req.redirected_from = None
                redirect_req.response.return_value = _make_response(status, headers, b'')
                page.goto.return_value = _make_response(200, {}, b'private HTML', redirected_from=redirect_req)
            else:
                page.goto.return_value = _make_response(status, headers, b'private HTML')
            playwright = MagicMock()
            playwright.chromium.launch.return_value = browser
            sync_playwright.return_value.__enter__.return_value = playwright
            with self.assertLogs('server') as logs:
                result = app.test_client().get('/api?q=privateQuery')
            self.assertEqual(result.status_code, 502)
            self.assertEqual(result.json['diagnostics']['reason'], reason)
            self.assertEqual(result.headers['Cache-Control'], 'no-store')
            browser.close.assert_called_once()
            for value in ('secret', 'private HTML', 'privateQuery'):
                self.assertNotIn(value, str(logs.output) + result.get_data(as_text=True))
