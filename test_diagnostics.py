import unittest
from unittest.mock import patch
from requests import Response
from app import app


class DiagnosticsTest(unittest.TestCase):
    @patch('server.requests.get')
    def test_upstream_errors(self, get):
        for status, headers, reason in [
            (403, {'cf-mitigated': 'challenge'}, 'Cloudflare browser challenge'),
            (403, {'Server': 'cloudflare'}, 'Access denied, cause unspecified'),
            (429, {'Retry-After': '60'}, 'Rate limited'),
        ]:
            response = Response()
            response.status_code = status
            response.headers.update(headers, **{'Set-Cookie': 'secret'})
            response._content = b'private HTML'
            get.return_value = response
            with self.assertLogs('server') as logs:
                result = app.test_client().get('/api?q=privateQuery')
            self.assertEqual(result.status_code, 502)
            self.assertEqual(result.json['diagnostics']['reason'], reason)
            self.assertEqual(result.headers['Cache-Control'], 'no-store')
            for value in ('secret', 'private HTML', 'privateQuery'):
                self.assertNotIn(value, str(logs.output) + result.get_data(as_text=True))
