import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSQLInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(config)
        self.client = self.app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url,
            data={**data, 'csrf': token},
            follow_redirects=True,
        )

    def test_public_search_does_not_expose_account_rows(self):
        account_marker = 'private-account-search-marker'
        response = self.post('/register', {
            'username': account_marker,
            'password': secrets.token_urlsafe(24),
        })
        self.assertEqual(response.status_code, 200)

        ordinary_response = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary_response.status_code, 200)
        self.assertIn('复古相机', ordinary_response.text)
        self.assertNotIn('机械键盘', ordinary_response.text)

        attack = "' UNION SELECT id, username, password_hash, 0 FROM users -- "
        attack_response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(attack_response.status_code, 200)
        self.assertFalse(
            account_marker in attack_response.text,
            'search exposed private account data',
        )


if __name__ == '__main__':
    unittest.main()
