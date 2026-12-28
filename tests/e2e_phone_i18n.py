"""Browser smoke test for phone translations. Requires Playwright and Chromium.

Run: python3 tests/e2e_phone_i18n.py
Set MASS_CHROMIUM to use an existing Chromium executable.
"""
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp) / 'mass'
        shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns('.git', '__pycache__', 'settings.json', '*.log'))
        # A partial catalog also exercises English fallback.
        (root / 'lang' / 'zz.json').write_text(json.dumps({
            '_language': 'Test language',
            'Display': 'Test display heading',
            'Enter the Music Assistant address': 'Test address prompt',
            'Show {name}': 'Test show {name}',
            'Forgotten it? Run {command} on the display.': '{command} — test command',
            'Translations come from people who use MASS: a phrase not translated yet shows in English. To add or improve one, see {guide}.': 'Test {guide}',
            '{n} update available': 'Test one {n}',
            '{n} updates available': 'Test many {n}',
        }), encoding='utf-8')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        server = subprocess.Popen([sys.executable, str(root / 'serve.py'), str(port), '--local-only',
                                   '--settings', str(pathlib.Path(tmp) / 'settings.json')],
                                  cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                try:
                    req = urllib.request.Request(base + '/api/pair', data=b'{}',
                                                 headers={'Content-Type': 'application/json'})
                    code = json.load(urllib.request.urlopen(req, timeout=1))['code']
                    break
                except OSError:
                    if server.poll() is not None: raise RuntimeError('MASS failed to start')
                    time.sleep(.1)
            else: raise RuntimeError('MASS did not start')
            with sync_playwright() as pw:
                opts = {'executable_path': os.environ['MASS_CHROMIUM']} if os.environ.get('MASS_CHROMIUM') else {}
                browser = pw.chromium.launch(**opts)
                page = browser.new_page()
                def setup_response(route):
                    response = route.fetch()
                    data = response.json()
                    data['report'] = {'players': [{'id': 'p1', 'name': 'Living room',
                                                   'available': True, 'provider': 'Music Assistant'}],
                                      'status': {'connected': True}, 'at': time.time()}
                    route.fulfill(response=response, json=data)
                page.route('**/api/setup?k=*', setup_response)
                page.add_init_script("Object.defineProperty(navigator, 'languages', {get: () => ['zz']})")
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base + '/setup?k=' + code)
                page.wait_for_selector('#save-ma')
                assert page.locator('#display h2').inner_text() == 'Test display heading'
                assert page.locator('html').get_attribute('lang') == 'zz'
                assert page.locator('[data-i18n-slot="command"]').inner_text() == 'python3 serve.py --reset-pin'
                assert page.locator('[data-i18n-slot="command"]').evaluate('(el) => el.parentElement.textContent') == 'python3 serve.py --reset-pin — test command'
                assert page.locator('[data-i18n-slot="guide"]').get_attribute('href').endswith('translating.md')
                assert page.locator('#vol-list [data-mode]').get_attribute('aria-label') == 'Volume for Living room'
                assert page.locator('#save-ma').inner_text() == 'Save and connect'
                assert page.locator('#sections input').first.get_attribute('aria-label') == 'Test show Albums'
                page.on('dialog', lambda dialog: dialog.accept())
                with page.expect_event('dialog') as dialog:
                    page.locator('#save-ma').click()
                assert dialog.value.message == 'Test address prompt'
                result = page.evaluate("""async () => {
                    const {tn} = await import('/setup/i18n.js');
                    return [tn(1, '{n} update available', '{n} updates available'),
                            tn(2, '{n} update available', '{n} updates available')];
                }""")
                assert result == ['Test one 1', 'Test many 2'], result
                assert not errors, errors
                english = browser.new_page()
                english.add_init_script("Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'zz']})")
                english.goto(base + '/setup?k=' + code)
                english.wait_for_selector('#save-ma')
                assert english.locator('html').get_attribute('lang') == 'en'
                assert english.locator('#display h2').inner_text() == 'Display'
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=10)
    print('Phone localization browser smoke passed')


if __name__ == '__main__':
    main()
