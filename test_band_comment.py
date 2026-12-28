import unittest
from unittest.mock import patch

from app import app


class BandCommentTest(unittest.TestCase):
    def test_band_details(self):
        for markup, expected in [
            ('<div id="band_comment">First &amp; last.<br><br>See <a>Band</a>.</div>',
             'First & last.\n\nSee Band.'),
            ('<div class="band_comment"><p>Notes…</p><a>Read more</a></div>', 'Notes…'),
            ('', ''),
        ]:
            page = '<div id="band_info"><h1>Band</h1></div>' + markup
            with self.subTest(markup=markup), patch('server.get', side_effect=[page, '<table></table>']):
                response = app.test_client().get('/api?p=/bands/Band/1')
                self.assertEqual(response.get_json()['band_comment'], expected)
