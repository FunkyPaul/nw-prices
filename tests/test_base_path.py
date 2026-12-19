"""NW Prices behind a path prefix (Caddy sends X-Forwarded-Prefix: /nw-prices).

Run: python -m unittest discover -s tests
"""
import os
import re
import tempfile
import unittest

_tmp = tempfile.mkdtemp()
os.environ.setdefault('NWP_DB', os.path.join(_tmp, 'prices.db'))
os.environ.setdefault('NWP_SECRET_KEY', 'test')
os.environ.setdefault('NWP_PASSWORD', 'test-password')

from app.web import app  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIX = {'X-Forwarded-Prefix': '/nw-prices', 'X-Forwarded-Proto': 'https', 'X-Forwarded-Host': 'example.test'}


class BasePath(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_links_and_assets_carry_the_prefix(self):
        page = self.c.get('/', headers=PREFIX).get_data(as_text=True)
        self.assertIn('href="/nw-prices/static/style.css', page)
        self.assertIn('src="/nw-prices/static/common.js', page)
        self.assertIn('window.NWP_BASE = "/nw-prices"', page)
        self.assertNotRegex(page, r'(href|src|action)="/(?!nw-prices)[a-z]')

    def test_no_prefix_still_works(self):
        page = self.c.get('/').get_data(as_text=True)
        self.assertIn('href="/static/style.css', page)
        self.assertIn('window.NWP_BASE = ""', page)

    def test_sign_in_returns_under_the_prefix(self):
        page = self.c.get('/login?next=/captures', headers=PREFIX).get_data(as_text=True)
        self.assertIn('location.href = "/nw-prices/captures"', page)

    def test_sign_in_ignores_other_sites(self):
        for bad in ('//evil.example', 'https://evil.example', '/\\evil.example'):
            page = self.c.get('/login', query_string={'next': bad}).get_data(as_text=True)
            self.assertIn('location.href = "/"', page, bad)

    def test_scripts_and_styles_use_no_fixed_root_paths(self):
        fixed = re.compile(r"""['"`]/(api|icons|static|item|login|captures|settings|export)\b|url\(['"]?/""")
        for folder in ('static',):
            for name in os.listdir(os.path.join(ROOT, 'app', folder)):
                if name.endswith(('.js', '.css')):
                    with open(os.path.join(ROOT, 'app', folder, name), encoding='utf-8') as f:
                        for n, line in enumerate(f, 1):
                            line = re.sub(r"\bapi\((['\"`])/api/", r'api(\1api/', line)  # api() adds the prefix
                            if fixed.search(line) and 'nwpUrl(' not in line:
                                self.fail(f'{name}:{n} uses a fixed root path: {line.strip()[:120]}')


if __name__ == '__main__':
    unittest.main()
