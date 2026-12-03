"""pi/install.sh, in a pretend Raspberry Pi: sudo, raspi-config, apt-get, usermod, udevadm and systemctl are stand-ins
that write down what they were asked, and the input devices are a touch screen that is also a mouse (27c0:0859), an
ordinary mouse, and a keyboard. Run: python3 tests/test_install.py"""
import os, pathlib, stat, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra if not cond else '')

t = pathlib.Path(tempfile.mkdtemp())
home, bin_, inp, log = t / 'home', t / 'bin', t / 'input', t / 'log'
for d in (home, bin_, inp, t / 'etc'): d.mkdir()
def tool(name, body):
    f = bin_ / name; f.write_text('#!/bin/bash\n' + body + '\n'); f.chmod(f.stat().st_mode | stat.S_IEXEC)
logline = f'echo "$(basename "$0") $*" >> {log}'
tool('sudo', f'echo "sudo $*" >> {log}; [ "$1" = -v ] && exit 0; exec "$@"')
for name in ('raspi-config', 'apt-get', 'usermod', 'modprobe', 'loginctl'): tool(name, logline)
tool('systemctl', logline)
tool('id', 'case "$1" in -u) echo 1000;; -nG) echo "mass adm sudo";; *) /usr/bin/id "$@";; esac')
tool('getent', '[ "$1" = group ] && case "$2" in input|i2c) echo "$2:x:1:";; *) exit 2;; esac')
# the input devices: what udevadm says about each
devs = {
    'event4': 'ID_BUS=usb\nID_VENDOR_ID=27c0\nID_MODEL_ID=0859\nID_INPUT=1\nID_INPUT_TOUCHSCREEN=1\nNAME="wch.cn TouchScreen"',
    'event14': 'ID_BUS=usb\nID_VENDOR_ID=27c0\nID_MODEL_ID=0859\nID_INPUT=1\nID_INPUT_MOUSE=1\nNAME="wch.cn TouchScreen"',
    'event5': 'ID_BUS=usb\nID_VENDOR_ID=046d\nID_MODEL_ID=c52b\nID_INPUT=1\nID_INPUT_MOUSE=1\nNAME="Logitech Wireless Mouse"',
    'event8': 'ID_BUS=usb\nID_VENDOR_ID=1a2c\nID_MODEL_ID=2124\nID_INPUT=1\nID_INPUT_KEYBOARD=1\nNAME="USB-compliant keyboard"',
    'event0': 'ID_INPUT=1\nNAME="vc4-hdmi-0"',
}
for n, p in devs.items(): (inp / n).write_text(''); (inp / (n + '.props')).write_text(p + '\n')
tool('udevadm', f'''{logline}
if [ "$1" = info ]; then for a in "$@"; do case "$a" in --name=*) cat "${{a#--name=}}.props";; esac; done; fi''')

RULE, MODS = t / 'etc' / '90-mass-touch.rules', t / 'etc' / 'mass-i2c-dev.conf'
env = dict(os.environ, HOME=str(home), USER='mass', PATH=f'{bin_}:/usr/bin:/bin', XDG_RUNTIME_DIR=str(t / 'run'),
           MASS_RULE=str(RULE), MASS_MODS=str(MODS), MASS_INPUT=str(inp / 'event*[0-9]'))
def run(*args):
    if log.exists(): log.unlink()
    r = subprocess.run(['bash', str(ROOT / 'pi' / 'install.sh'), *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr, (log.read_text() if log.exists() else '')

code, out, calls = run('--dry-run')
check('a dry run changes nothing', code == 0 and not RULE.exists() and not MODS.exists() and not (home / '.config').exists()
      and 'would write' in out and 'nothing was changed' in out, out)
check('  and says what it would do', 'sudo raspi-config nonint do_boot_behaviour B4' in out and 'sudo apt-get install -y ddcutil' in out, out)

code, out, calls = run()
check('it runs through', code == 0 and 'Done.' in out, out)
check('Desktop Autologin on, screen blanking off (raspi-config, no menus)',
      'raspi-config nonint do_boot_behaviour B4' in calls and 'raspi-config nonint do_blanking 1' in calls, calls)
check('ddcutil installed, and i2c-dev loaded at every start', 'apt-get install -y ddcutil' in calls and 'i2c-dev' in MODS.read_text()
      and 'modprobe i2c-dev' in calls, calls)
check('added to the input and i2c groups', 'usermod -aG input mass' in calls and 'usermod -aG i2c mass' in calls, calls)
rule = RULE.read_text() if RULE.exists() else ''
check('the touch screen that is also a mouse: its mouse half ignored', 'ATTRS{idVendor}=="27c0", ATTRS{idProduct}=="0859", ENV{ID_INPUT_MOUSE}=="1", ENV{LIBINPUT_IGNORE_DEVICE}="1"' in rule, rule)
check('  and nothing else (not the ordinary mouse or the keyboard)', '046d' not in rule and '1a2c' not in rule and rule.count('ATTRS{idVendor}') == 1, rule)
check('  it says so, by name', 'wch.cn TouchScreen (27c0:0859)' in out, out)
unit = home / '.config/systemd/user/mass.service'
check('MASS\'s server as a user service, Chromium at start, a black desktop', unit.exists() and str(ROOT) in unit.read_text()
      and (home / '.config/autostart/mass-kiosk.desktop').exists() and 'desktop_bg=#000000' in (home / '.config/pcmanfm/default/desktop-items-0.conf').read_text()
      and 'systemctl --user enable mass.service' in calls, calls)
check('it asks for a restart (groups, touch screen)', 'restart is needed' in out, out)

code, out, calls = run()
check('run again: the touch screen is already set up, nothing written twice', code == 0 and 'already set up for real touch' in out and 'tee' not in calls, (out, calls))

code, out, calls = run('--remove')
check('--remove: start-up, the touch rule and the module file gone', code == 0 and not unit.exists() and not RULE.exists() and not MODS.exists()
      and not (home / '.config/autostart/mass-kiosk.desktop').exists(), out)

# a plain touch screen (no mouse half): no rule
(inp / 'event14.props').write_text(devs['event14'].replace('27c0', '9999') + '\n')
code, out, calls = run()
check('a touch screen without a mouse half: no rule', code == 0 and not RULE.exists() and 'none found' in out, out)

# not as root
env2 = dict(env); tool('id', 'case "$1" in -u) echo 0;; *) echo root;; esac')
r = subprocess.run(['bash', str(ROOT / 'pi' / 'install.sh')], env=env2, capture_output=True, text=True, stdin=subprocess.DEVNULL)
check('run with sudo: it says not to', r.returncode != 0 and 'not with sudo' in r.stderr, r.stderr)
print('ALL OK' if ok else 'SOME FAILED')
