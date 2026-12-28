"""The phone may fetch catalogs and setup assets, but cannot browse the display's files."""
import functools
import http.server
import json
import pathlib
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import serve


class RemoteHandler(serve.Handler):
    def local(self):
        return False

    def log_message(self, *args):
        pass


class PhoneRoutes(unittest.TestCase):
    def test_only_named_catalogs_and_setup_assets_are_public(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(serve, 'ROOT', pathlib.Path(tmp)):
            root = pathlib.Path(tmp)
            (root / 'lang').mkdir()
            (root / 'lang' / 'zz.json').write_text('{"_language":"Test","Display":"Test display"}')
            (root / 'lang' / 'template.json').write_text('{}')
            (root / 'setup').mkdir()
            (root / 'setup' / 'setup.js').write_text('// setup')
            (root / 'setup' / 'i18n.js').write_text('// i18n')
            (root / 'config.js').write_text('private')
            handler = functools.partial(RemoteHandler, directory=tmp)
            server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f'http://127.0.0.1:{server.server_port}'

            def get(path):
                try:
                    with urllib.request.urlopen(base + path) as r:
                        return r.status, r.read()
                except urllib.error.HTTPError as e:
                    with e: return e.code, e.read()

            try:
                status, body = get('/setup/languages')
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body), {'zz': 'Test'})
                status, body = get('/setup/catalog/zz.json')
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)['Display'], 'Test display')
                for path in ('/setup/setup.js', '/setup/i18n.js'):
                    self.assertEqual(get(path)[0], 200, path)
                for path in ('/config.js', '/lang/zz.json', '/setup/other.js',
                             '/setup/catalog/../config.js', '/setup/catalog/%2e%2e/config.js'):
                    self.assertEqual(get(path)[0], 403, path)
                self.assertEqual(get('/setup/catalog/aa.json')[0], 404)
                self.assertEqual(get('/setup/catalog/template.json')[0], 403)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == '__main__':
    unittest.main()
