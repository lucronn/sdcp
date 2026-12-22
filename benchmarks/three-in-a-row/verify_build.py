"""Rebuild both notebooks, compile their native helpers, and run both source suites."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'racing-health/steering-timeline'))
from run import DOWNLOAD, prepare

if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    root = cli.parse_args().root.resolve()
    tag = DOWNLOAD + 'reused-flash-pictures/'
    prepare(root, source_url=tag+'practice-source.tar.gz',
            source_sha='d75557500d02b1054c3790f95fedfada2f1db4b0089cdec3ef5a42febb7e0505',
            book_url=tag+'sdcp-contest.ipynb', study_dir=HERE, patch_file='player.patch',
            test_file='test_line_board.py', test_name='test_line_board.py', test_counts=(579, 583))
