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
import json, os, pathlib, platform, re, subprocess, sys, threading, time, urllib.error, urllib.request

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
    def __init__(self, root, state_path, enabled, diag=lambda lines: None, auto=lambda: {}, system=None):
        self.root, self.state_path, self.enabled, self.diag = pathlib.Path(root), pathlib.Path(state_path), enabled, diag
        self.auto, self.system = auto, system       # auto(): the settings' updates.auto; system: System (below), or None
        self.version = version_of(self.root)
        self.build = self.head()     # the commit this server started on: an update from a branch keeps the version, not this
        self.build_date = self.head_date()   # and when it was made (to tell builds of dev apart)
        self.latest, self.checked, self.error, self.busy = None, 0, None, None
        self.tried_path = self.state_path.with_name('update.night')   # the night MASS last updated itself (or tried to):
                                                    # kept in a file, as updating (and going back) restarts the server
        self.lock = threading.Lock()
        self.pull_info = None                       # on a branch (dev): what's new on GitHub, from fetch_branch()

    # ---- what the display and the phone are told ----
    def status(self):
        st = self.state()
        avail = bool(self.latest and parse(self.latest['version']) > parse(self.version)) and not self.branch()
        return {'version': self.version, 'check': bool(self.enabled()), 'checked': self.checked, 'error': self.error,
                'available': avail, 'latest': self.latest if avail else None, 'busy': self.busy,
                'canUpdate': self.is_git() and not self.branch(), 'branch': self.branch(), 'pull': self.pull_info if self.branch() else None,
                'back': (('before the update' if st.get('kind') == 'pull' else st.get('from_version'))
                         if st.get('status') in ('ok', 'pending') and st.get('to_version') == self.version and st.get('from')
                         and st.get('kind') != 'follow' else None),   # (after switching branch: Follow dev / Back to the releases instead)
                'last': {k: st.get(k) for k in ('status', 'from_version', 'to_version', 'reason') if st.get(k)} or None,
                'auto': self.auto_settings(), 'system': self.system.status() if self.system else None}

    def auto_settings(self):
        a = self.auto() or {}
        return {k: bool(a.get(k)) for k in ('mass', 'os', 'sendspin')} if isinstance(a, dict) else {}

    def state(self):
        try: return json.loads(self.state_path.read_text())
        except (OSError, ValueError): return {}

    def save(self, st):
        tmp = self.state_path.with_suffix('.tmp'); tmp.write_text(json.dumps(st, indent=1)); os.replace(tmp, self.state_path)

    # ---- checking ----
    def check(self):
        """Ask GitHub for the latest release (or, on a branch such as dev, what's new on it). Returns an error, or None."""
        if self.branch(): return self.fetch_branch()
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

    def fetch_branch(self):
        """On a branch (dev): fetch it, and see how many changes on GitHub this copy hasn't got, with their titles."""
        b = self.branch()
        try:
            self.git('fetch', '--force', 'origin', f'+refs/heads/{b}:refs/remotes/origin/{b}', timeout=300)
            behind = int(self.git('rev-list', '--count', f'HEAD..origin/{b}'))
            ahead = int(self.git('rev-list', '--count', f'origin/{b}..HEAD'))
            changes = [l for l in (self.git('log', '--no-merges', '--format=%s', '-n', '15', f'HEAD..origin/{b}', check=False) or '').splitlines() if l.strip()]
            dirty = bool((self.git('status', '--porcelain', '--untracked-files=no', check=False) or '').strip())
            self.pull_info = {'behind': behind, 'ahead': ahead, 'changes': changes, 'dirty': dirty}
            self.error = None
        except Exception as e:
            self.error = f"Couldn't look at {b} on GitHub (" + (str(e) or e.__class__.__name__)[:160] + ')'
        self.checked = time.time()
        return self.error

    def pull(self, restart):
        """On a branch (dev): bring this copy up to date with it, as `git pull` would, then restart. The same care as
        an update: it has to start before MASS switches over, the display has to come back on it, and Go back undoes it."""
        with self.lock:
            b = self.branch()
            if self.busy: return 'Already updating'
            if not b: return 'This MASS follows the releases: use Update'
            err = self.fetch_branch()
            if err: return err
            p = self.pull_info
            if not p['behind']: return f'Already up to date with {b}'
            if p['dirty']: return 'This copy has changes made on the Pi itself, so it is left alone: update it with git pull'
            if p['ahead']: return f'This copy has changes of its own that {b} on GitHub hasn\'t got, so it is left alone: update it with git pull'
            self.busy = 'updating'
        try:
            frm, frm_v = self.git('rev-parse', 'HEAD'), self.version
            self.diag([f'pull: {b}: {p["behind"]} new change(s)'])
            self.move_to(f'origin/{b}')     # (a fast-forward: this copy has nothing of its own)
            to_v = version_of(self.root)
            err = self.selftest()
            if err:
                self.move_to(frm)
                self.save({'status': 'failed', 'kind': 'pull', 'from_version': frm_v, 'to_version': to_v, 'reason': f'The latest {b} did not start: {err}', 'at': time.time()})
                self.busy = None
                return f'The latest {b} did not start, so MASS stays as it was: {err}'
            self.save({'status': 'pending', 'kind': 'pull', 'from': frm, 'from_version': frm_v, 'to_version': to_v, 'at': time.time()})
            self.diag([f'pull: on the latest {b}; restarting'])
        except Exception as e:
            self.busy = None
            return 'Could not update: ' + str(e)[:300]
        self.busy = 'restarting'
        restart()
        return None

    def follow(self, target, restart):
        """Switch this copy to follow dev (the developer option on the About tab), or back to the releases (main, which
        holds only released code). The same care as an update: it has to start before MASS switches over, and the
        display has to come back on it, or MASS goes back by itself."""
        if target not in ('dev', 'main'): return 'Unknown branch'
        with self.lock:
            if self.busy: return 'Already updating'
            if not self.is_git(): return "This copy of MASS wasn't installed with git, so it can't switch: see the README"
            cur = self.branch()
            if target == 'dev' and cur == 'dev': return 'Already following dev'
            if target == 'main' and not cur: return 'Already following the releases'
            if (self.git('status', '--porcelain', '--untracked-files=no', check=False) or '').strip():
                return 'This copy has changes made on the Pi itself, so it is left alone: switch it with git'
            self.busy = 'updating'
        try:
            frm, frm_v = self.git('rev-parse', 'HEAD'), self.version
            frm_branch = self.git('rev-parse', '--abbrev-ref', 'HEAD', check=False) or 'HEAD'
            self.diag([f'follow: {frm_branch} -> {target}: fetching'])
            self.git('fetch', '--force', '--tags', 'origin', f'+refs/heads/{target}:refs/remotes/origin/{target}', timeout=300)
            self.git('checkout', '--force', '-B', target, f'origin/{target}')
            self.git('branch', f'--set-upstream-to=origin/{target}', target, check=False)
            self.forget_branch()
            to_v = version_of(self.root)
            err = self.selftest()
            if err:
                self.restore(frm, frm_branch)
                self.save({'status': 'failed', 'kind': 'follow', 'from_version': frm_v, 'to_version': to_v, 'reason': f'{target} did not start: {err}', 'at': time.time()})
                self.busy = None
                return f'{target} did not start, so MASS stays as it was: {err}'
            self.save({'status': 'pending', 'kind': 'follow', 'from': frm, 'from_branch': frm_branch, 'to_branch': target,
                       'from_version': frm_v, 'to_version': to_v, 'at': time.time()})
            self.diag([f'follow: on {target} ({to_v}); restarting'])
        except Exception as e:
            self.busy = None
            try: self.restore(frm, frm_branch)
            except Exception: pass
            return 'Could not switch: ' + str(e)[:300]
        self.busy = 'restarting'
        restart()
        return None

    def run(self):
        """In the background: a first look a minute after starting, then about once a day (when the setting is on)."""
        def loop():
            time.sleep(int(os.environ.get('MASS_UPDATE_FIRST', 60)))
            while True:
                try:
                    if (self.enabled() or self.auto_settings().get('mass')) and time.time() - self.checked >= DAY - 60: self.check()
                    self.overnight()
                except Exception as e:
                    self.diag([f'update loop: {e.__class__.__name__}: {e}'])
                time.sleep(int(os.environ.get('MASS_UPDATE_EVERY', 60)))
        threading.Thread(target=loop, daemon=True).start()
        self.watch_after_update()

    def overnight(self):
        """Updating MASS by itself (updates.auto.mass): once a night, between 3 and 5 in the morning, with a fresh look
        first. The music carries on (it plays on the player, not the display); the display reloads on the new version."""
        if not self.auto_settings().get('mass') or self.busy or not self.is_git() or self.branch(): return
        now = time.localtime(time.time() + int(os.environ.get('MASS_CLOCK_SHIFT', 0)))   # (the tests move the clock)
        night = time.strftime('%Y-%m-%d', now)
        try: tried = self.tried_path.read_text().strip()
        except OSError: tried = None
        if not 3 <= now.tm_hour < 5 or tried == night: return
        self.tried_path.write_text(night + '\n')
        if time.time() - self.checked > 3600: self.check()
        st = self.status()
        if st['available']:
            self.diag([f'updating by itself overnight: {self.version} -> {st["latest"]["version"]}'])
            self.update(self.restart_fn)

    # ---- git ----
    def branch(self):
        """A copy following a branch other than main (dev, on a test display): updated with `git pull`, not to the
        releases, which would take it back. None for main, a release, or no git. (Asked at most once a minute.)"""
        now = time.time()
        if not hasattr(self, '_branch') or now - self._branch[0] > int(os.environ.get('MASS_BRANCH_EVERY', 60)):
            b = self.git('rev-parse', '--abbrev-ref', 'HEAD', check=False) if self.is_git() else None
            self._branch = (now, b.strip() if b and b.strip() not in ('main', 'master', 'HEAD') else None)
        return self._branch[1]

    def forget_branch(self):
        if hasattr(self, '_branch'): del self._branch

    def restore(self, frm, frm_branch=None):
        """Back to commit `frm`, on the branch it was on (after switching branch), or on the current one."""
        if frm_branch and frm_branch != 'HEAD': self.git('checkout', '--force', '-B', frm_branch, frm)
        elif frm_branch == 'HEAD': self.git('checkout', '--force', '--detach', frm)
        else: self.move_to(frm)
        self.forget_branch()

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
            if self.branch(): return f'This MASS follows the {self.branch()} branch: update it with git pull'
            self.busy = 'updating'
        try:
            frm, frm_v, to = self.git('rev-parse', 'HEAD'), self.version, self.latest
            self.diag([f'update: {frm_v} -> {to["version"]}: fetching'])
            self.git('fetch', '--force', '--tags', 'origin', timeout=300)
            # the release's own version number must be the one it is released as: one that isn't (core/version.js
            # not changed before tagging) would call itself the old version, keep offering itself, and go back by itself
            inside = re.search(r"VERSION = '([^']*)'", self.git('show', f'refs/tags/{to["tag"]}:core/version.js', check=False) or '')
            if not inside or inside.group(1) != to['version']:
                says = inside.group(1) if inside else 'no version'
                why = (f'The release {to["tag"]} says it is MASS {says} inside (a slip when the release was made), so MASS '
                       f'stays on {frm_v}. The next release will put it right.')
                self.diag([f'update: {to["tag"]} says {says} inside; not updating'])
                self.save({'status': 'failed', 'from_version': frm_v, 'to_version': to['version'], 'reason': why, 'at': time.time()})
                self.busy = None
                return why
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
        try: self.restore(st['from'], st.get('from_branch'))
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
            try: self.restore(st2['from'], st2.get('from_branch'))
            except Exception as e: self.diag([f'update: could not go back: {e}']); return
            self.save({**st2, 'status': 'rolled-back', 'reason': f'The display did not come back on {self.version}, so MASS went back by itself'})
            self.restart_fn()
        threading.Thread(target=guard, daemon=True).start()

    def head(self):
        """This copy's commit (short), or None when it isn't a git copy."""
        try: return (self.git('rev-parse', '--short=12', 'HEAD', check=False) or '').strip() or None
        except Exception: return None

    def head_date(self):
        """When this copy's commit was made (ISO 8601), or None."""
        try: return (self.git('log', '-1', '--format=%cI', 'HEAD', check=False) or '').strip() or None
        except Exception: return None

    def display_says(self, version, build=None):
        """The display reported in, running `version` (and the code of commit `build`): an update it was waiting for has
        worked. After an update from a branch the version is often the same, so there the commit has to match too: a
        page still showing the old code doesn't count."""
        st = self.state()
        if st.get('kind') in ('pull', 'follow') and self.build and build != self.build: return
        if st.get('status') == 'pending' and version == self.version == st.get('to_version'):
            self.save({**st, 'status': 'ok', 'at': time.time()})
            self.diag([f'update: the display is back on {self.version}: done'])

    restart_fn = staticmethod(lambda: None)


class System:
    """Raspberry Pi OS's and the music player's updates, done by pi/mass-system as root (see that file). MASS only reads
    what it found (/var/lib/mass/system.json) and starts its jobs: mass-system@<job>.service, which a sudoers rule lets
    this user start, and nothing more."""
    JOBS = ('check', 'upgrade', 'sendspin', 'reboot')

    def __init__(self, root):
        self.repo_helper = pathlib.Path(root) / 'pi' / 'mass-system'
        self.helper = pathlib.Path(os.environ.get('MASS_HELPER', '/usr/local/lib/mass/mass-system'))
        self.state_path = pathlib.Path(os.environ.get('MASS_SYSTEM_STATE', '/var/lib/mass/system.json'))
        self.systemctl = os.environ.get('MASS_SYSTEMCTL', 'sudo -n /usr/bin/systemctl').split()
        self.started = None                         # {'job', 'at'}: just asked for, before the helper says it runs

    @staticmethod
    def helper_version(path):
        try: m = re.search(r'^VERSION = (\d+)', path.read_text(), re.M)
        except OSError: return None
        return int(m.group(1)) if m else None

    def status(self):
        have = self.helper_version(self.helper)
        if have is None: return {'installed': False, 'pi': self.on_pi(), **self.machine()}
        try: st = json.loads(self.state_path.read_text())
        except (OSError, ValueError): st = {}
        run = st.get('running')
        if run:   # the helper was stopped half way (a restart, say): not running any more
            try: os.kill(int(run.get('pid', 0)), 0)
            except ProcessLookupError: run = None
            except (PermissionError, ValueError, TypeError): pass
        if not run and self.started and time.time() - self.started['at'] < 20: run = {'job': self.started['job']}
        return {**self.machine(), 'installed': True, 'outdated': (self.helper_version(self.repo_helper) or 0) > have,
                'os': st.get('os'), 'sendspin': st.get('sendspin'), 'reboot': bool(st.get('reboot')),
                'checked': st.get('checked'), 'running': run and run.get('job'), 'last': st.get('last')}

    @classmethod
    def machine(cls):
        """What to call this computer and its system on the screens: a Pi and Raspberry Pi OS, or a PC and (say) Debian."""
        if cls.on_pi(): return {'device': 'Pi', 'osName': 'Raspberry Pi OS'}
        name = ''
        try:
            for line in pathlib.Path('/etc/os-release').read_text(errors='ignore').splitlines():
                if line.startswith('NAME='): name = line[5:].strip().strip('"').split(' ')[0]
        except OSError: pass
        return {'device': 'PC', 'osName': name or 'the system'}

    @staticmethod
    def details():
        """What this computer is, for a problem report: its model, processor, memory, disk, system and temperature.
        Nothing that identifies it or the home: no names, addresses, serial numbers or accounts."""
        def read(p):
            try: return pathlib.Path(p).read_text(errors='ignore').strip().strip('\x00')
            except OSError: return ''
        model = read('/proc/device-tree/model') or ' '.join(x for x in (read('/sys/class/dmi/id/sys_vendor'), read('/sys/class/dmi/id/product_name')) if x)
        cpu, cores = '', 0
        for line in read('/proc/cpuinfo').splitlines():
            if line.startswith('model name') and not cpu: cpu = line.split(':', 1)[1].strip()
            if line.startswith('processor'): cores += 1
        mem = {}
        for line in read('/proc/meminfo').splitlines():
            k, _, v = line.partition(':')
            if k in ('MemTotal', 'MemAvailable'): mem[k] = int(v.split()[0]) // 1024
        osname = ''
        for line in read('/etc/os-release').splitlines():
            if line.startswith('PRETTY_NAME='): osname = line.split('=', 1)[1].strip('"')
        out = {'model': model[:80], 'cpu': ' '.join(cpu.split())[:80], 'cores': cores or os.cpu_count(),
               'memMB': mem.get('MemTotal'), 'memFreeMB': mem.get('MemAvailable'), 'os': osname[:60], 'kernel': platform.release()[:40],
               'python': platform.python_version()}
        try: st = os.statvfs('/'); out['diskFreeGB'] = round(st.f_bavail * st.f_frsize / 1e9, 1)
        except OSError: pass
        t = read('/sys/class/thermal/thermal_zone0/temp')
        if t.isdigit(): out['tempC'] = round(int(t) / 1000)
        up = read('/proc/uptime').split()
        if up: out['uptimeH'] = round(float(up[0]) / 3600, 1)
        return out

    @staticmethod
    def on_pi():
        try: return 'Raspberry Pi' in pathlib.Path('/proc/device-tree/model').read_text(errors='ignore')
        except OSError: return False

    def start(self, job):
        """Start one of the helper's jobs. Returns an error, or None."""
        if job not in self.JOBS: return 'Unknown job'
        if self.helper_version(self.helper) is None:
            return "This Pi isn't set up to update itself from MASS: run ~/mass/pi/install.sh again."
        try:
            r = subprocess.run(self.systemctl + ['start', '--no-block', f'mass-system@{job}.service'], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired) as e:
            return f"Couldn't start it: {e}"
        if r.returncode:
            return "Couldn't start it" + (": run ~/mass/pi/install.sh again" if 'password' in (r.stderr or '') else '') + f" ({(r.stderr or '').strip()[:160]})"
        self.started = {'job': job, 'at': time.time()}
        return None

