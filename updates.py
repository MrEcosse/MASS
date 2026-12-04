"""MASS's updates: telling that a newer release is out, and changing to it on a tap, with a way back.

- Checking (only with the "Check for updates" setting on): about once a day, MASS's server asks GitHub for the latest
  release of MASS. It is the one thing besides Music Assistant (and Home Assistant, if set up) that MASS talks to, and it
  sends nothing about you: a plain request for the release list.
- Updating (only when asked, on the display or the phone): MASS installed with git (as pi/install.sh does) moves to the
  release's tag. Before restarting on it, the new version is started once on its own (serve.py --selftest); if that
  fails, MASS stays as it was. After restarting, the display must come back on the new version within a couple of
  minutes, or MASS goes back to the version before by itself. The settings (settings.json and the rest) are never touched:
  git leaves files it doesn't track alone.
- Going back: the version before an update is remembered, and "Go back" returns to it.
The state of an update is kept in update.json beside the settings.
"""
import json, os, pathlib, re, subprocess, sys, threading, time, urllib.error, urllib.request

REPO = 'MrEcosse/MASS'
RELEASES = os.environ.get('MASS_RELEASES_URL', f'https://api.github.com/repos/{REPO}/releases/latest')
DAY = int(os.environ.get('MASS_UPDATE_EVERY', 24 * 3600))     # how often to check
CONFIRM = int(os.environ.get('MASS_UPDATE_CONFIRM', 150))      # seconds for the display to come back after an update


def version_of(root):
    """The version in core/version.js, such as '1.0.0'."""
    m = re.search(r"VERSION\s*=\s*'([^']+)'", pathlib.Path(root, 'core', 'version.js').read_text())
    return m.group(1) if m else '0'


def parse(v):
    """'v1.2.3' -> (1, 2, 3), for comparing versions."""
    return tuple(int(x) for x in re.findall(r'\d+', str(v))[:3]) or (0,)


class Updater:
    def __init__(self, root, state_path, enabled, diag=lambda lines: None):
        self.root, self.state_path, self.enabled, self.diag = pathlib.Path(root), pathlib.Path(state_path), enabled, diag
        self.version = version_of(self.root)
        self.latest, self.checked, self.error, self.busy = None, 0, None, None
        self.lock = threading.Lock()

    # ---- what the display and the phone are told ----
    def status(self):
        st = self.state()
        avail = bool(self.latest and parse(self.latest['version']) > parse(self.version))
        return {'version': self.version, 'check': bool(self.enabled()), 'checked': self.checked, 'error': self.error,
                'available': avail, 'latest': self.latest if avail else None, 'busy': self.busy,
                'canUpdate': self.is_git(), 'back': st.get('from_version') if st.get('status') in ('ok', 'pending') and st.get('to_version') == self.version else None,
                'last': {k: st.get(k) for k in ('status', 'from_version', 'to_version', 'reason') if st.get(k)} or None}

    def state(self):
        try: return json.loads(self.state_path.read_text())
        except (OSError, ValueError): return {}

    def save(self, st):
        tmp = self.state_path.with_suffix('.tmp'); tmp.write_text(json.dumps(st, indent=1)); os.replace(tmp, self.state_path)

    # ---- checking ----
    def check(self):
        """Ask GitHub for the latest release. Returns an error, or None."""
        try:
            req = urllib.request.Request(RELEASES, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'MASS-update-check'})
            with urllib.request.urlopen(req, timeout=15) as r: j = json.loads(r.read().decode())
            tag = j.get('tag_name') or ''
            if not re.match(r'^v?\d+(\.\d+){0,2}$', tag): raise ValueError(f'odd release tag {tag!r}')
            self.latest = {'version': tag.lstrip('v'), 'tag': tag, 'name': (j.get('name') or tag)[:120],
                           'notes': (j.get('body') or '')[:6000], 'url': j.get('html_url') or '', 'published': j.get('published_at') or ''}
            self.error = None
        except urllib.error.HTTPError as e:   # 404: no releases yet, or the project isn't public
            self.error = ("GitHub has no MASS release to offer yet." if e.code == 404
                          else f"GitHub didn't answer properly (HTTP {e.code}). MASS tries again later.")
        except Exception as e:   # no network, GitHub busy: try again later
            self.error = "Couldn't reach GitHub (" + (str(e) or e.__class__.__name__)[:160] + "). MASS tries again later."
        self.checked = time.time()
        return self.error

    def run(self):
        """In the background: a first look a minute after starting, then about once a day (when the setting is on)."""
        def loop():
            time.sleep(int(os.environ.get('MASS_UPDATE_FIRST', 60)))
            while True:
                if self.enabled() and time.time() - self.checked >= DAY - 60: self.check()
                time.sleep(60)
        threading.Thread(target=loop, daemon=True).start()
        self.watch_after_update()

    # ---- git ----
    def is_git(self):
        return (self.root / '.git').exists() and bool(self.git('rev-parse', 'HEAD', check=False))

    def git(self, *args, check=True, timeout=120):
        r = subprocess.run(['git', '-C', str(self.root), *args], capture_output=True, text=True, timeout=timeout)
        if check and r.returncode: raise RuntimeError((r.stderr or r.stdout).strip()[:300] or 'git failed')
        return r.stdout.strip() if r.returncode == 0 else ''

    def move_to(self, ref):
        branch = self.git('rev-parse', '--abbrev-ref', 'HEAD', check=False) or 'HEAD'
        if branch == 'HEAD': self.git('checkout', '--force', '--detach', ref)
        else: self.git('checkout', '--force', '-B', branch, ref)   # the branch follows, so a later `git pull` still works

    def selftest(self):
        """Start the version now on disk once, on its own: None if it works, else what went wrong."""
        try:
            r = subprocess.run([sys.executable, str(self.root / 'serve.py'), '--selftest', '--settings', str(self.state_path.with_name('settings.json'))],
                               capture_output=True, text=True, timeout=40, cwd=str(self.root))
        except subprocess.TimeoutExpired: return 'it did not start in time'
        return None if r.returncode == 0 else ((r.stderr or r.stdout).strip().splitlines() or ['it did not start'])[-1][:300]

    # ---- updating, and going back ----
    def update(self, restart):
        """Move to the latest release. restart() is called to start MASS again on it. Returns an error, or None."""
        with self.lock:
            if self.busy: return 'Already updating'
            if not (self.latest and parse(self.latest['version']) > parse(self.version)): return 'There is no newer version'
            if not self.is_git(): return 'This copy of MASS was not installed with git, so it can\'t update itself: see the README'
            self.busy = 'updating'
        try:
            frm, frm_v, to = self.git('rev-parse', 'HEAD'), self.version, self.latest
            self.diag([f'update: {frm_v} -> {to["version"]}: fetching'])
            self.git('fetch', '--force', '--tags', 'origin', timeout=300)
            self.move_to('refs/tags/' + to['tag'])
            err = self.selftest()
            if err:
                self.move_to(frm)
                self.diag([f'update: {to["version"]} did not start ({err}); staying on {frm_v}'])
                self.save({'status': 'failed', 'from_version': frm_v, 'to_version': to['version'], 'reason': f'The new version did not start: {err}', 'at': time.time()})
                self.busy = None
                return f'The new version did not start, so MASS stays on {frm_v}: {err}'
            self.save({'status': 'pending', 'from': frm, 'from_version': frm_v, 'to_version': to['version'], 'at': time.time()})
            self.diag([f'update: on {to["version"]}; restarting'])
        except Exception as e:
            self.busy = None
            return 'Could not update: ' + str(e)[:300]
        self.busy = 'restarting'
        restart()
        return None

    def back(self, restart):
        """Go back to the version before the last update."""
        st = self.state()
        if not st.get('from') or st.get('to_version') != self.version: return 'There is no version to go back to'
        try: self.move_to(st['from'])
        except Exception as e: return 'Could not go back: ' + str(e)[:300]
        self.save({**st, 'status': 'went-back', 'reason': 'Went back on request', 'at': time.time()})
        self.diag([f'update: going back to {st["from_version"]}'])
        self.busy = 'restarting'
        restart()
        return None

    # after restarting on a new version: the display has to come back on it, or MASS goes back by itself
    def watch_after_update(self):
        st = self.state()
        if st.get('status') != 'pending' or st.get('to_version') != self.version: return
        self.diag([f'update: started on {self.version}; waiting for the display'])
        def guard():
            time.sleep(CONFIRM)
            st2 = self.state()
            if st2.get('status') != 'pending': return
            self.diag([f'update: the display did not come back on {self.version}; going back to {st2.get("from_version")}'])
            try: self.move_to(st2['from'])
            except Exception as e: self.diag([f'update: could not go back: {e}']); return
            self.save({**st2, 'status': 'rolled-back', 'reason': f'The display did not come back on {self.version}, so MASS went back by itself'})
            self.restart_fn()
        threading.Thread(target=guard, daemon=True).start()

    def display_says(self, version):
        """The display reported in, running `version`: an update it was waiting for has worked."""
        st = self.state()
        if st.get('status') == 'pending' and version == self.version == st.get('to_version'):
            self.save({**st, 'status': 'ok', 'at': time.time()})
            self.diag([f'update: the display is back on {self.version}: done'])

    restart_fn = staticmethod(lambda: None)
