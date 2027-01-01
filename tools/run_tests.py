"""Run MASS's tests, each with the pretend Music Assistant (tests/mock_ma.py) set up the way that test needs.

  python3 tools/run_tests.py              every test
  python3 tools/run_tests.py e2e_party    just the ones named (without .py)
  python3 tools/run_tests.py --unit       just the tests that need no browser

The end-to-end tests need Playwright with Chromium (pip install playwright, then playwright install chromium).
Each one gets a fresh mock, as some tests change what it holds. A test passes when it exits with 0 and prints no FAIL."""
import pathlib, socket, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'

# name, the mock's options (None: no mock), the test's own arguments after the port
E2E = [
    ('e2e_albums', [], []),
    ('e2e_avpages', ['players'], []),
    ('e2e_drag', [], []),
    ('e2e_empty', ['audiobooks', 'podcasts'], []),
    ('e2e_lang', [], []),
    ('e2e_library', [], []),
    ('e2e_live', [], []),
    ('e2e_offline', ['offline'], []),
    ('e2e_outage', [], []),
    ('e2e_party', ['party'], []),
    ('e2e_party noplugin', [], ['noplugin']),
    ('e2e_pause', [], []),
    ('e2e_playlists', [], []),
    ('e2e_radio_art', [], []),
    ('e2e_room', [], []),
    ('e2e_sections', [], []),
    ('e2e_settings', ['players'], []),
    ('e2e_sleep', [], []),
    ('e2e_sleepface', [], []),
    ('e2e_sources', [], []),
    ('e2e_volume', [], []),
    ('e2e_warmup', [], []),
    ('e2e_whatsnew', [], []),
]
UNIT = ['test_serve', 'test_update', 'test_system', 'test_install', 'test_release']
PORT = 8097


def wait_for(port, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        try:
            socket.create_connection(('127.0.0.1', port), timeout=0.5).close(); return True
        except OSError:
            time.sleep(0.2)
    return False


def failed_in(out):
    # most tests print PASS or FAIL for each check and ALL OK at the end, but exit with 0 either way
    return any(l.startswith('FAIL') or l.startswith('Traceback') for l in out.splitlines()) or 'SOME FAILED' in out


def run(cmd, timeout=600):
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        out = r.stdout + r.stderr
        return r.returncode == 0 and not failed_in(out), out
    except subprocess.TimeoutExpired as e:
        return False, f'timed out after {timeout} s\n' + ((e.stdout or b'').decode(errors='replace') if isinstance(e.stdout, bytes) else (e.stdout or ''))


def e2e(name, mock, extra):
    script = name.split()[0]
    m = subprocess.Popen([sys.executable, str(TESTS / 'mock_ma.py'), str(PORT), *mock], cwd=ROOT,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_for(PORT): return False, 'the mock did not start'
        return run([sys.executable, str(TESTS / f'{script}.py'), str(PORT), *extra])
    finally:
        m.terminate()
        try: m.wait(5)
        except subprocess.TimeoutExpired: m.kill()


def main():
    args = sys.argv[1:]
    unit_only = '--unit' in args
    wanted = [a for a in args if not a.startswith('--')]
    jobs = [(u, None, None) for u in UNIT] + ([] if unit_only else E2E)
    if wanted: jobs = [j for j in jobs if j[0].split()[0] in wanted]
    if not jobs: sys.exit('No such test: ' + ', '.join(wanted))
    failed = []
    for name, mock, extra in jobs:
        t = time.time()
        ok, out = run([sys.executable, str(TESTS / f'{name}.py')]) if mock is None else e2e(name, mock, extra)
        print(f'{"PASS" if ok else "FAIL"}  {name}  ({time.time() - t:.0f} s)', flush=True)
        if not ok:
            failed.append(name)
            print('      ' + '\n      '.join(l for l in out.splitlines() if l.strip())[-3000:], flush=True)
    print(f'\n{len(jobs) - len(failed)} of {len(jobs)} passed' + (': failed ' + ', '.join(failed) if failed else ''))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
