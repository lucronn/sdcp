"""Run the notebook's embedded sources and tests from a separate directory."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def check(book, installed, source, kit, development=None):
    installed.mkdir()
    cells = json.loads(book.read_bytes())['cells']
    for cell in cells:
        code = ''.join(cell['source'])
        if code.startswith('%%writefile '):
            directive, body = code.split('\n', 1)
            (installed / directive.split()[1]).write_text(body)
    helpers, = [c for c in cells if c['id'] == 'native-helpers']
    subprocess.run([sys.executable, '-c', ''.join(helpers['source']) + '\nassert len(results) == 6 and all(results.values())'],
                   cwd=installed, check=True)
    assert (installed / 'agent.py').read_bytes() == (source / 'agent.py').read_bytes()
    suites = [(source / 'tests', 'test*.py', source, 712), (HERE, 'test_solid_marks.py', source, 3)]
    if development:
        suites.append((development / 'tests', 'test*.py', development, 714))
    for tests, pattern, support, count in suites:
        env = {**os.environ, 'PYTHONPATH': os.pathsep.join(map(str, (installed, support, kit)))}
        completed = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', tests, '-p', pattern],
                         cwd=installed, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if completed.returncode:
            print(completed.stdout)
            completed.check_returncode()
        assert f'Ran {count} tests' in completed.stdout and completed.stdout.rstrip().endswith('OK')
        assert 'skipped' not in completed.stdout
        print(completed.stdout.splitlines()[-3:])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('book', 'installed', 'source', 'kit'):
        p.add_argument(name, type=Path)
    p.add_argument('--development', type=Path)
    a = p.parse_args()
    check(*(getattr(a, k).resolve() for k in ('book', 'installed', 'source', 'kit')),
          a.development.resolve() if a.development else None)
