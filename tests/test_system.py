"""Tests of pi/mass-system (Raspberry Pi OS's and the player's updates, run as root on the Pi) and of serve.py's side
of it (updates.System), with stand-ins for apt-get, runuser and systemctl. Run: python3 tests/test_system.py"""
import json, os, pathlib, stat, subprocess, sys, tempfile, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import updates

t = pathlib.Path(tempfile.mkdtemp()); bin_ = t / 'bin'; bin_.mkdir(); log = t / 'calls.log'
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, '' if cond else extra)
def tool(name, body):
    p = bin_ / name; p.write_text('#!/bin/bash\n' + body + '\n'); p.chmod(p.stat().st_mode | stat.S_IEXEC)

# apt-get: two updates to begin with, none once upgraded (or a cut-off earlier update, if asked for)
tool('apt-get', f'''echo "apt-get $*" >> {log}
case "$*" in
  *"-s full-upgrade"*) [ -f {t}/upgraded ] || printf 'Inst chromium [1] (2 Raspberry Pi)\\nInst raspi-firmware [3] (4)\\nConf chromium\\n';;
  *"-y "*full-upgrade*) if [ -f {t}/interrupted ]; then rm {t}/interrupted; echo "E: dpkg was interrupted, you must manually run 'dpkg --configure -a'"; exit 100; fi
                        printf 'Setting up chromium (2) ...\\nSetting up raspi-firmware (4) ...\\n'; touch {t}/upgraded;;
esac''')
tool('dpkg', f'echo "dpkg $*" >> {log}')
tool('systemctl', f'echo "systemctl $*" >> {log}')
# runuser -u sendspin -- bash -lc '...': uv's answers
tool('runuser', f'''echo "runuser $*" >> {log}
case "$*" in *"uv tool list"*) [ -f {t}/ssup ] && echo "sendspin v9.2.0" || echo "sendspin v9.1.0";;
  *"uv tool upgrade sendspin"*) touch {t}/ssup; echo "Updated sendspin v9.1.0 -> v9.2.0";; esac''')
unit = t / 'sendspin.service'
pypi = t / 'pypi.json'; pypi.write_text(json.dumps({'info': {'version': '9.2.0'}}))
settings = t / 'settings.json'
STATE = t / 'state' / 'system.json'
helper = t / 'mass-system'
# the helper, as root would run it: the player's service at a test path
src = (ROOT / 'pi' / 'mass-system').read_text().replace("'/etc/systemd/system/sendspin.service'", repr(str(unit)))
helper.write_text(src); helper.chmod(0o755)
env = dict(os.environ, PATH=f'{bin_}:/usr/bin:/bin', MASS_SYSTEM_STATE=str(STATE), MASS_SETTINGS=str(settings), MASS_PYPI=pypi.as_uri())

def job(name):
    log.write_text('')
    r = subprocess.run([sys.executable, str(helper), name], env=env, capture_output=True, text=True, timeout=60)
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    return r, st, log.read_text()

r, st, calls = job('version')
check('version: says its version', r.stdout.strip() == str(updates.System.helper_version(ROOT / 'pi' / 'mass-system')), r.stdout)
r, st, calls = job('check')
check('check: the OS updates, from apt\'s own simulation', st.get('os') == {'count': 2, 'packages': ['chromium', 'raspi-firmware']} and 'apt-get update -qq' in calls, (st, r.stderr))
check('  not a player: no player part', st.get('sendspin') is None and 'runuser' not in calls, st)
check('  not running any more, and nothing to report as done', st.get('running') is None and 'last' not in st, st)
check('  the state file readable by everyone (MASS reads it)', oct(STATE.stat().st_mode & 0o777) == '0o644', oct(STATE.stat().st_mode))

unit.write_text('[Service]\n')
r, st, calls = job('check')
check('a player: its version, and the latest on PyPI', st.get('sendspin') == {'installed': '9.1.0', 'latest': '9.2.0'}, st.get('sendspin'))

(t / 'interrupted').touch()
r, st, calls = job('upgrade')
check('upgrade: an earlier cut-off update finished first, then the updates installed', 'dpkg --configure -a' in calls
      and st.get('last', {}).get('ok') and st['last']['message'] == 'Installed 2 updates.' and st['os']['count'] == 0, (st.get('last'), calls))
check('  keeping changed config files, with no questions', '--force-confold' in calls and 'full-upgrade' in calls, calls)

r, st, calls = job('sendspin')
check('sendspin: updated as its own user, and restarted', 'runuser -u sendspin -- bash -lc cd ~ && uv tool upgrade sendspin' in calls
      and 'systemctl restart sendspin.service' in calls and st['sendspin'] == {'installed': '9.2.0', 'latest': '9.2.0'} and st['last']['ok'], (calls, st))

# overnight
(t / 'upgraded').unlink(); (t / 'ssup').unlink()
settings.write_text(json.dumps({'updates': {'check': False}}))
STATE.unlink()
r, st, calls = job('auto')
check('auto, with updates off: doesn\'t even look', calls == '' and not STATE.exists(), calls)
settings.write_text(json.dumps({'updates': {'check': True, 'auto': {'mass': True, 'os': False, 'sendspin': False}}}))
r, st, calls = job('auto')
check('auto, checking on but nothing by itself: only looks', st['os']['count'] == 2 and '-y ' not in calls and 'uv tool upgrade' not in calls, calls)
settings.write_text(json.dumps({'updates': {'check': True, 'auto': {'mass': True, 'os': True, 'sendspin': True}}}))
r, st, calls = job('auto')
check('auto, all on: the OS updates and the player installed, and said so', st['os']['count'] == 0 and st['sendspin']['installed'] == '9.2.0'
      and st['last']['message'].startswith('Overnight: Installed 2 updates.'), st.get('last'))
r, st, calls = job('nonsense')
check('an unknown job is refused', r.returncode != 0, r)
r, st, calls = job('reboot')
check('reboot: says so, then restarts the Pi', 'systemctl reboot' in calls and st['last']['job'] == 'reboot', calls)

# ---- serve.py's side: updates.System ----
os.environ.update(MASS_HELPER=str(helper), MASS_SYSTEM_STATE=str(STATE), MASS_SYSTEMCTL=f'{bin_}/systemctl')
sysm = updates.System(ROOT)
s = sysm.status()
check('System: installed, with what the helper found', s['installed'] and s['os']['count'] == 0 and not s['outdated'] and s['running'] is None, s)
log.write_text('')
err = sysm.start('upgrade')
check('System.start: starts the job\'s service, and nothing else', err is None and log.read_text().strip() == 'systemctl start --no-block mass-system@upgrade.service', log.read_text())
check('  and says it is running until the helper does', sysm.status()['running'] == 'upgrade')
check('  an unknown job isn\'t started', sysm.start('rm') == 'Unknown job')
st = json.loads(STATE.read_text()); st['running'] = {'job': 'upgrade', 'pid': 999999, 'since': 1}; STATE.write_text(json.dumps(st)); sysm.started = None
check('a job that was stopped half way (its process gone) isn\'t shown as running', sysm.status()['running'] is None, sysm.status())
helper.write_text(src.replace('VERSION = 1', 'VERSION = 0'))
check('an older helper than the repo\'s: "outdated" (run the installer again)', sysm.status()['outdated'])
helper.unlink()
check('no helper: not installed, and starting says to run the installer', sysm.status()['installed'] is False and 'install.sh' in sysm.start('check'))

print('ALL OK' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
