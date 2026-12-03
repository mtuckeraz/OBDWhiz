"""Start the fixed maintenance units installed by install-pi.sh."""
import subprocess
import sys
import threading


UPDATE_UNIT = 'proactive-update.service'


class PiSystem:
    def __init__(self, root):
        self.lock = threading.Lock()
        self.root = root

    @staticmethod
    def systemctl(*args):
        try:
            return subprocess.run(['/usr/bin/systemctl', '--no-ask-password', *args],
                                  capture_output=True, text=True, timeout=8, check=True).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError('Pi maintenance is unavailable. Run install-pi.sh --service to set it up.') from exc

    def status(self):
        if sys.platform != 'linux':
            return {'available': False}
        try:
            output = self.systemctl('show', '-p', 'LoadState,ActiveState,Result,ExecMainStartTimestampMonotonic',
                                    UPDATE_UNIT)
        except ValueError:
            return {'available': False}
        values = dict(line.split('=', 1) for line in output.splitlines() if '=' in line)
        return {'available': values.get('LoadState') == 'loaded',
                'canUpdate': (self.root / '.git').exists(),
                'updating': values.get('ActiveState') in ('activating', 'active', 'deactivating'),
                'result': values.get('Result'), 'lastStarted': values.get('ExecMainStartTimestampMonotonic')}

    def start(self, action):
        unit = {'update': UPDATE_UNIT, 'reboot': 'reboot.target'}.get(action)
        if not unit:
            raise ValueError('Choose Update or Reboot.')
        with self.lock:
            state = self.status()
            if not state['available']:
                raise ValueError('Run install-pi.sh --service on the Pi to enable maintenance.')
            if state['updating']:
                raise ValueError('Wait for the GitHub update to finish.')
            if action == 'update' and not state['canUpdate']:
                raise ValueError('GitHub updates require an installation cloned from the GitHub repository.')
            mode = ('--job-mode=replace-irreversibly',) if action == 'reboot' else ()
            self.systemctl('--no-block', *mode, 'start', unit)
        return {'accepted': True}
