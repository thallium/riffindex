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
                self.assertEqual(response.get_json()['has_more'], 'Read more' in markup)

    @patch('server.get', return_value='Full <b>notes</b>.<br>More.')
    def test_expand(self, get):
        response = app.test_client().get('/api?p=/bands/Band/12&notes=full')
        self.assertEqual(response.get_json(), {'band_comment': 'Full notes.\nMore.'})
        get.assert_called_once_with('/band/read-more/id/12')
