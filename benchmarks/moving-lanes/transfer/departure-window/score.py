"""Read both original cameras and check all the registered transfer conditions."""
import argparse
import json
from pathlib import Path
import sys

from courses import BOOKS, COURSES, HERE

sys.path.insert(0,str(HERE.parent/'bay-footprint'))
from score_panel import score_course


def score(root, source):
    sys.path.insert(0,str(source))
    from jpeg_rows import read_rows

    cases = {name: score_course(name, root/name, read_rows, courses=COURSES,
                                notebooks=(BOOKS['release'], BOOKS['trial'])) for name in COURSES}
    fresh = [case for name, case in cases.items() if name != 'june']
    gains = [len(case['trial']['occupied_bays']) - len(case['release']['occupied_bays'])
             for case in fresh]
    distinct = len({case['release']['first_jpeg'] for case in cases.values()}) == len(cases)
    complete = all(case['comparison']['complete'] and case['comparison']['matched'] for case in fresh)
    return dict(courses=cases, fresh_bay_differences=gains, distinct_openings=distinct,
                transfer_pass=complete and min(gains)>=0 and max(gains)>0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root','source','output'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(score(args.root.resolve(),args.source.resolve()),indent=2)+'\n')
