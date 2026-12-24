"""Compare both frozen notebooks on a known loss and three unopened river courses."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'decision-clock'))
from full_game import COURSES as ORIGINAL_COURSES, TRIAL as PARENT, prepare, record

CANDIDATE = '71572b1978bbb204574657085571f88a52bc934fcf2fb6cbd2fc81eb7a85a054'
COURSES = {'march': ORIGINAL_COURSES['march'],
           **{name: ('2029-' + day, 'bay-width-2029-' + day)
              for name, day in [('april','04-20'), ('june','06-15'), ('august','08-17')]}}


def play(root, role, course):
    source, book, kit = prepare(root, True)
    if role == 'trial':
        subprocess.run(['patch','-p1','-i',str(HERE/'player.patch')], cwd=source, check=True)
        book = root/'footprint.ipynb'
        subprocess.run([sys.executable,'build_submission.py',book], cwd=source, check=True)
    assert sha256(book.read_bytes()).hexdigest() == (CANDIDATE if role == 'trial' else PARENT)
    record(root, role, source, book, kit, *COURSES[course], 1.5)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('role', choices=('release','trial'))
    cli.add_argument('course', choices=COURSES)
    args = cli.parse_args()
    play(args.root.resolve(), args.role, args.course)
