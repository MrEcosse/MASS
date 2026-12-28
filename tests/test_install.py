"""pi/install.sh, in a pretend Raspberry Pi: sudo, raspi-config, apt-get, usermod, udevadm and systemctl are stand-ins
that write down what they were asked, and the input devices are a touch screen that is also a mouse (27c0:0859), an
ordinary mouse, and a keyboard. Run: python3 tests/test_install.py"""
import json, os, pathlib, stat, subprocess, sys, tempfile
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
# sudo: written down, then run as it is (as us); -n and -u <user> dropped, and a login shell made a plain one (so a
# login shell's PATH doesn't lose the stand-ins)
tool('sudo', f'''echo "sudo $*" >> {log}; [ "$1" = -v ] && exit 0
[ "$1" = -n ] && shift; [ "$1" = -u ] && shift 2; [ "$1" = bash ] && [ "$2" = -lc ] && {{ shift 2; exec bash -c "$@"; }}; exec "$@"''')
for name in ('raspi-config', 'apt-get', 'usermod', 'modprobe', 'loginctl', 'curl'): tool(name, logline)
tool('useradd', logline + f'; touch {t}/ssuser')
tool('ldconfig', 'true')                                  # no libportaudio or libopenblas yet
tool('hostname', 'echo lounge')
# uv: "tool list" says sendspin once it has been installed
tool('uv', logline + f'''
case "$1 $2" in "tool list") [ -f {t}/ssinstalled ] && echo "sendspin v9.1.0";; "tool install") touch {t}/ssinstalled;; "tool dir") echo {t}/ssbin;; esac''')
tool('systemctl', logline)
tool('visudo', logline)
tool('id', f'''case "$1" in -u) if [ "$2" = sendspin ]; then [ -f {t}/ssuser ] && echo 999 || exit 1; else echo 1000; fi;;
  -nG) echo "mass adm sudo";; *) /usr/bin/id "$@";; esac''')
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
# the sound cards: the screen's HDMI (twice, as on a Pi 5) and a DAC HAT
CARDS = t / 'cards'
HAT = ''' 0 [vc4hdmi0      ]: vc4-hdmi - vc4-hdmi-0
                      vc4-hdmi-0
 1 [vc4hdmi1      ]: vc4-hdmi - vc4-hdmi-1
                      vc4-hdmi-1
 2 [IQaudIODAC    ]: IQaudIODAC - IQaudIODAC
                      IQaudIODAC
'''
CARDS.write_text(HAT)
SSHOME, SSUNIT, ALSA, PFILE, OLDCONF = t / 'sendspin', t / 'etc' / 'sendspin.service', t / 'etc' / '60-mass-player.conf', t / 'pi-player.txt', t / 'etc' / 'asound.conf'
(t / 'drm' / 'card1-HDMI-A-1').mkdir(parents=True); (t / 'drm' / 'card1-HDMI-A-1' / 'status').write_text('connected\n')
env = dict(os.environ, HOME=str(home), USER='mass', PATH=f'{bin_}:/usr/bin:/bin', XDG_RUNTIME_DIR=str(t / 'run'),
           MASS_RULE=str(RULE), MASS_MODS=str(MODS), MASS_INPUT=str(inp / 'event*[0-9]'), MASS_CARDS=str(CARDS),
           MASS_SS_HOME=str(SSHOME), MASS_SS_UNIT=str(SSUNIT), MASS_ALSA_CONF=str(ALSA), MASS_PLAYER_FILE=str(PFILE),
           MASS_OLD_ASOUND=str(OLDCONF), MASS_DRM=str(t / 'drm'),
           MASS_HELPER_DIR=str(t / 'lib'), MASS_UNIT_DIR=str(t / 'units'), MASS_SUDOERS=str(t / 'etc' / 'sudoers-mass'),
           MASS_SETTINGS_FILE=str(t / 'settings.json'))
(t / 'units').mkdir()
SETS, SUDO = t / 'settings.json', t / 'etc' / 'sudoers-mass'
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
check('no keyboard, no --player: the music player is only offered', 'pi/install.sh --player' in out and not SSUNIT.exists(), out)
# updates from MASS: the helper where only root changes it, its services, the one rule; overnight only offered
helper = t / 'lib' / 'mass-system'
check('updates: the helper copied, owned by root (installed with sudo)', helper.exists() and helper.read_text() == (ROOT / 'pi' / 'mass-system').read_text()
      and f'sudo install -m 0755 {ROOT}/pi/mass-system {helper}' in calls, calls)
svc = (t / 'units' / 'mass-system@.service').read_text() if (t / 'units' / 'mass-system@.service').exists() else ''
check('  its service runs the helper, with MASS\'s settings', f'ExecStart={helper} %i' in svc and f'MASS_SETTINGS={SETS}' in svc, svc)
check('  the nightly timer, on', 'OnCalendar=*-*-* 03:30' in (t / 'units' / 'mass-system-auto.timer').read_text() and 'systemctl enable --now mass-system-auto.timer' in calls, calls)
rule = SUDO.read_text() if SUDO.exists() else ''
check('  the rule: MASS may start exactly its four jobs, nothing else', rule.count('/usr/bin/systemctl start --no-block mass-system@') == 4
      and 'mass ALL=(root) NOPASSWD: ' in rule and 'ALL=(root) NOPASSWD: ALL' not in rule and 'visudo -cqf' in calls, (rule, calls))
check('  overnight: only offered, with no keyboard', 'pi/install.sh --auto-updates' in out and not SETS.exists(), out)

code, out, calls = run()
check('run again: the touch screen is already set up, nothing written twice', code == 0 and 'already set up for real touch' in out and 'tee' not in calls, (out, calls))

code, out, calls = run('--remove')
check('--remove: the updates helper, its services and the rule gone too', not helper.exists() and not SUDO.exists()
      and not (t / 'units' / 'mass-system@.service').exists() and 'systemctl disable --now mass-system-auto.timer' in calls, calls)
check('--remove: start-up, the touch rule and the module file gone', code == 0 and not unit.exists() and not RULE.exists() and not MODS.exists()
      and not (home / '.config/autostart/mass-kiosk.desktop').exists(), out)

# ---- this Pi as a music player ----
OLDCONF.write_text('pcm.sendspin {\n  type plug\n  slave.pcm "hw:CARD=IQaudIODAC,DEV=0"\n}\n')   # made by hand, as the docs once said
code, out, calls = run('--player', '--dry-run')
check('--player --dry-run: says what it would do, changes nothing', code == 0 and 'pcm.mass_player' in out and 'would run: sudo useradd' in out
      and not SSUNIT.exists() and not ALSA.exists() and not PFILE.exists(), out)
code, out, calls = run('--player')
alsa = ALSA.read_text() if ALSA.exists() else ''
check('--player: the HAT chosen over HDMI, through a converting output', code == 0 and 'slave.pcm "hw:CARD=IQaudIODAC,DEV=0"' in alsa and 'type plug' in alsa, (out, alsa))
check('  its own user, in the audio group, with the libraries it needs', 'useradd -r -m -d' in calls and 'usermod -aG audio sendspin' in calls
      and 'apt-get install -y libportaudio2 libopenblas0' in calls, calls)
check('  Sendspin installed with uv', 'uv tool install --python 3.13 sendspin' in calls, calls)
cfg = SSHOME / '.config/sendspin/settings-daemon.json'
conf = json.loads(cfg.read_text()) if cfg.exists() else {}
check('  its settings: named after the Pi, playing to mass_player', conf == {'name': 'MASS lounge', 'audio_device': 'mass_player'}, conf)
unit = SSUNIT.read_text() if SSUNIT.exists() else ''
check('  a service that starts at boot, as the sendspin user', f'ExecStart=/usr/bin/env {t}/ssbin/sendspin daemon' in unit and 'User=sendspin' in unit
      and 'systemctl enable sendspin.service' in calls and 'systemctl restart sendspin.service' in calls, (unit, calls))
check('  the phone page learns its name, and the end says what to choose', PFILE.read_text().strip() == 'MASS lounge' and '"This device" beside "MASS lounge"' in out, out)
check('  the hand-made /etc/asound.conf from before is taken out', not OLDCONF.exists(), out)

cfg.write_text(json.dumps({'name': 'MASS Lounge', 'audio_device': 'sendspin', 'player_volume': 40}))
code, out, calls = run('--player')
conf = json.loads(cfg.read_text())
check('  no complaint that the hand-made file is already gone, and the card named once', 'No such file' not in out
      and 'out of IQaudIODAC;' in out and 'IQaudIODAC (IQaudIODAC)' not in out, out)
check('again: its name and other settings kept, not installed twice, the output put right',
      conf == {'name': 'MASS Lounge', 'audio_device': 'mass_player', 'player_volume': 40} and 'uv tool install' not in calls
      and 'already installed' in out and 'useradd' not in calls, (conf, calls))

code, out, calls = run('--no-player')
check('--no-player: the player isn\'t touched', code == 0 and 'Music on this Pi' not in out and 'sendspin' not in calls, out)

CARDS.write_text(HAT.split(' 2 [')[0])        # the HAT taken off: only HDMI
code, out, calls = run('--player')
check('no HAT: the screen\'s HDMI sound (the port it is on)', 'slave.pcm "hdmi:CARD=vc4hdmi0,DEV=0"' in ALSA.read_text(), ALSA.read_text())
CARDS.write_text('--- no soundcards ---\n')
code, out, calls = run('--player')
check('no sound at all: says so, and changes nothing', code == 0 and 'no sound output found' in out and 'restart sendspin' not in calls, out)
CARDS.write_text(HAT)

code, out, calls = run('--no-player', '--auto-updates')
up = json.loads(SETS.read_text()).get('updates') if SETS.exists() else None
check('--auto-updates: MASS, the OS and the player all by themselves overnight (and checking on)', up == {'check': True, 'auto': {'mass': True, 'os': True, 'sendspin': True}}, up)
check('  MASS restarted to take it up', 'systemctl --user restart mass.service' in calls, calls)
code, out, calls = run('--no-player')
check('again, not asked again: it says what it is', 'updating by itself overnight: on' in out and 'install -m 0755' not in calls, out)
code, out, calls = run('--no-player', '--no-auto-updates')
up = json.loads(SETS.read_text())['updates']
check('--no-auto-updates: all off, checking left on', up == {'check': True, 'auto': {'mass': False, 'os': False, 'sendspin': False}}, up)

code, out, calls = run('--remove-player')
check('--remove-player: the service, the output and the name gone; the user left', code == 0 and not SSUNIT.exists() and not ALSA.exists()
      and not PFILE.exists() and 'systemctl disable --now sendspin.service' in calls and 'userdel' not in calls, (out, calls))

# a plain touch screen (no mouse half): no rule
(inp / 'event14.props').write_text(devs['event14'].replace('27c0', '9999') + '\n')
run('--remove')
code, out, calls = run()
check('a touch screen without a mouse half: no rule', code == 0 and not RULE.exists() and 'none found' in out, out)

# ---- a PC (an old Intel NUC) with Debian installed without a desktop: no raspi-config ----
run('--remove'); run('--remove-player')
import shutil; shutil.rmtree(home / '.config', ignore_errors=True)   # a fresh PC
(inp / 'event14.props').write_text(devs['event14'] + '\n')            # the touch screen that is also a mouse, again
GREET = t / 'etc' / 'greetd.toml'
(t / 'etc' / 'greetd.toml').write_text('[default_session]\ncommand = "agreety --cmd /bin/sh"\n')   # Debian's own
NUC = ''' 0 [HDMI           ]: HDA-Intel - HDA Intel HDMI
                      HDA Intel HDMI at 0xf7d14000 irq 50
 1 [PCH            ]: HDA-Intel - HDA Intel PCH
                      HDA Intel PCH at 0xf7d10000 irq 49
'''
CARDS.write_text(NUC)
envpc = dict(env, MASS_MACHINE='pc', MASS_GREETD=str(GREET))
def runpc(*args):
    if log.exists(): log.unlink()
    r = subprocess.run(['bash', str(ROOT / 'pi' / 'install.sh'), *args], env=envpc, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr, (log.read_text() if log.exists() else '')
code, out, calls = runpc('--dry-run')
check('PC: a dry run says it would install the desktop and Chromium, and changes nothing', code == 0 and 'labwc' in out and 'chromium' in out
      and 'raspi-config' not in calls + out.replace("raspi-config isn't", '') and 'Setting up the PC' in out and '[initial_session]' in out
      and not (home / '.config' / 'labwc' / 'autostart').exists(), out)
code, out, calls = runpc('--no-player', '--no-auto-updates')
lw = home / '.config' / 'labwc' / 'autostart'
check('PC: installs labwc, Chromium, wlopm and greetd (no extras)', 'apt-get install -y --no-install-recommends' in calls
      and all(p in calls for p in ('labwc', 'chromium', 'wlopm', 'greetd')), calls)
g = GREET.read_text()
check('PC: greetd starts labwc logged in as you, and Debian\'s own config is kept to put back', '[initial_session]' in g and 'command = "labwc"' in g
      and 'user = "mass"' in g and (t / 'etc' / 'greetd.toml.before-mass').exists() and 'systemctl enable greetd' in calls
      and 'systemctl set-default graphical.target' in calls, g)
check('PC: labwc\'s autostart opens MASS full screen (no Pi desktop files)', lw.exists() and 'mass-kiosk.sh' in lw.read_text()
      and not (home / '.config' / 'autostart' / 'mass-kiosk.desktop').exists() and not (home / '.config' / 'pcmanfm').exists(), lw.read_text() if lw.exists() else '')
check('PC: ddcutil, the groups and the touch rule as on a Pi', 'apt-get install -y ddcutil' in calls and 'usermod -aG input mass' in calls and RULE.exists(), calls)
check('PC: it says PC, not Pi', 'restart the PC' in out and 'the Pi' not in out, out)
code, out, calls = runpc('--no-player', '--no-auto-updates')
check('PC: run again, the desktop is left as it is', 'already logs in by itself' in out and 'enable greetd' not in calls, (out, calls))
code, out, calls = runpc('--player', '--no-auto-updates')
check('PC: the player plays from the NUC\'s own sound (the headphone socket) before HDMI', 'hw:CARD=PCH,DEV=0' in ALSA.read_text(), ALSA.read_text())
code, out, calls = runpc('--player=HDMI', '--no-auto-updates')
check('PC: --player=HDMI plays through the screen\'s speakers instead', 'hdmi:CARD=HDMI,DEV=0' in ALSA.read_text() and "the screen's speakers" in out, ALSA.read_text())
code, out, calls = runpc('--player', '--no-auto-updates')
check('PC: run again, the player keeps the card chosen', 'hdmi:CARD=HDMI,DEV=0' in ALSA.read_text(), ALSA.read_text())
code, out, calls = runpc('--player=Speakers', '--no-auto-updates')
check('PC: a card that isn\'t there is refused, and the cards are listed', code != 0 and 'no sound card called Speakers' in out and 'PCH' in out, out)
runpc('--remove-player')
CARDS.write_text(NUC.split(' 1 [')[0])
runpc('--remove-player'); code, out, calls = runpc('--player', '--no-auto-updates')
check('PC: with only HDMI sound, the HDMI', 'hdmi:CARD=HDMI,DEV=0' in ALSA.read_text(), ALSA.read_text())
runpc('--remove-player')
code, out, calls = runpc('--remove')
check('PC: --remove takes the autostart out and puts Debian\'s greetd config back', code == 0 and not lw.exists()
      and 'agreety --cmd /bin/sh' in GREET.read_text() and 'asks for your name' in out, out)
CARDS.write_text(HAT)

# not as root
env2 = dict(env); tool('id', 'case "$1" in -u) echo 0;; *) echo root;; esac')
r = subprocess.run(['bash', str(ROOT / 'pi' / 'install.sh')], env=env2, capture_output=True, text=True, stdin=subprocess.DEVNULL)
check('run with sudo: it says not to', r.returncode != 0 and 'not with sudo' in r.stderr, r.stderr)
print('ALL OK' if ok else 'SOME FAILED')
