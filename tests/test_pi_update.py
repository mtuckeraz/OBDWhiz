from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


BASH = shutil.which('bash')


@unittest.skipUnless(sys.platform == 'linux' and shutil.which('git') and BASH,
                     'Pi update script requires Git and Bash on Linux')
class PiUpdateTests(unittest.TestCase):
    def test_fast_forward_and_keep_dirty_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            upstream = root / 'upstream'
            upstream.mkdir()
            checkout = root / 'checkout'

            def git(directory, *args):
                return subprocess.run(['git', *args], cwd=directory, capture_output=True,
                                      text=True, timeout=30, check=True).stdout.strip()

            git(upstream, 'init', '-b', 'main')
            git(upstream, 'config', 'user.name', 'Test')
            git(upstream, 'config', 'user.email', 'test@example.com')
            (upstream / 'tools').mkdir()
            shutil.copyfile(Path(__file__).resolve().parents[1] / 'tools/update_pi.sh',
                            upstream / 'tools/update_pi.sh')
            release = upstream / 'release.txt'
            release.write_text('first', encoding='utf-8')
            git(upstream, 'add', '.')
            git(upstream, 'commit', '-m', 'First')
            git(root, 'clone', str(upstream), str(checkout))
            git(checkout, 'config', f'url.{upstream.as_uri()}.insteadOf',
                'https://github.com/mtuckeraz/ProActive.git')
            release.write_text('second', encoding='utf-8')
            git(upstream, 'commit', '-am', 'Second')

            def update():
                return subprocess.run([BASH, 'tools/update_pi.sh'], cwd=checkout,
                                      capture_output=True, text=True, timeout=30)

            child_release = checkout / release.name
            child_release.write_text('local edit', encoding='utf-8')
            refused = update()
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(child_release.read_text(encoding='utf-8'), 'local edit')
            git(checkout, 'restore', release.name)
            updated = update()
            self.assertEqual(updated.returncode, 0, updated.stdout + updated.stderr)
            self.assertEqual(git(checkout, 'rev-parse', 'HEAD'), git(upstream, 'rev-parse', 'HEAD'))
            self.assertEqual(child_release.read_text(encoding='utf-8'), 'second')
