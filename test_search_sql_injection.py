import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = Path(self.tmp.name) / 'shop.db'
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(self.database),
        })
        self.client = self.app.test_client()

    def test_unauthenticated_search_does_not_expose_password_hashes(self):
        username = f'search-fixture-{secrets.token_hex(8)}'
        password = secrets.token_urlsafe(24)

        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        registration = self.client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        })
        self.assertEqual(registration.status_code, 302)

        with sqlite3.connect(self.database) as database:
            row = database.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()
        self.assertIsNotNone(row)
        password_hash = row[0]

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "%' UNION SELECT 1, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            password_hash,
            response.text,
            'search results exposed a user password hash',
        )
