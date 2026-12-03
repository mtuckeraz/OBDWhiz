"""Render a system service for the installing user; never run the app as root."""
from pathlib import Path
import re
import json
import sys


def quoted(value, *, executable=False):
    if any(c in value for c in '\r\n\0'):
        raise ValueError('Service paths must not contain line breaks or NUL.')
    value = value.replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%')
    if executable:
        value = value.replace('$', '$$')
    return f'"{value}"'


def working_directory(value):
    # Unlike ExecStart, WorkingDirectory does not strip shell-style quotes or
    # backslash escapes. Only systemd specifiers need escaping here.
    if any(ord(c) < 32 or ord(c) == 127 for c in value) or value != value.strip() or value.endswith('\\'):
        raise ValueError('Unsupported control characters or trailing whitespace/backslash in service directory.')
    return value.replace('%', '%%')


def validate_identity(user, group):
    for name in (user, group):
        if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_-]*\$?', name):
            raise ValueError('Unsupported system user/group name.')


def render(directory, user, group):
    validate_identity(user, group)
    root = Path(directory).resolve()
    return f'''[Unit]
Description=ProActive Raspberry Pi diagnostic workbench
After=bluetooth.service network.target local-fs.target
Requires=bluetooth.service

[Service]
Type=simple
User={user}
Group={group}
SupplementaryGroups=bluetooth dialout
WorkingDirectory={working_directory(str(root))}
ExecStart={quoted(str(root / '.venv/bin/python'), executable=True)} {quoted(str(root / 'server.py'), executable=True)} --lan
Restart=on-failure
RestartSec=5
KillSignal=SIGINT
TimeoutStopSec=60
UMask=0077
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
'''


def render_update(directory, user, group):
    validate_identity(user, group)
    root = Path(directory).resolve()
    return f'''[Unit]
Description=Update ProActive from GitHub
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User={user}
Group={group}
WorkingDirectory={working_directory(str(root))}
ExecStart=/bin/bash {quoted(str(root / 'tools/update_pi.sh'), executable=True)}
ExecStartPost=+/usr/bin/systemctl --no-block restart proactive.service
TimeoutStartSec=15min
UMask=0077
NoNewPrivileges=true
PrivateTmp=true
'''


def render_policy(directory, user, group):
    validate_identity(user, group)
    return f'''polkit.addRule(function(action, subject) {{
    if (action.id === "org.freedesktop.systemd1.manage-units" &&
        subject.user === {json.dumps(user)} && action.lookup("verb") === "start" &&
        (action.lookup("unit") === "proactive-update.service" || action.lookup("unit") === "reboot.target")) {{
        return polkit.Result.YES;
    }}
}});
'''


if __name__ == '__main__':
    modes = {'app': render, 'update': render_update, 'policy': render_policy}
    if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] not in modes):
        sys.exit('Usage: render_service.py DIRECTORY USER GROUP [app|update|policy]')
    mode = sys.argv[4] if len(sys.argv) == 5 else 'app'
    print(modes[mode](*sys.argv[1:4]), end='')
