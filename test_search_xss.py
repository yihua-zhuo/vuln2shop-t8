import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchTermEscapingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

    def test_search_term_is_rendered_as_text(self):
        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('咖啡豆', ordinary.text)
        self.assertIn('搜索关键词：咖啡', ordinary.text)

        attack = '<b>SEARCH_MARKER</b>'
        response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(response.status_code, 200)
        self.assertIn('SEARCH_MARKER', response.text)
        self.assertNotIn(attack, response.text, 'search term must not be rendered as HTML')


if __name__ == '__main__':
    unittest.main()
