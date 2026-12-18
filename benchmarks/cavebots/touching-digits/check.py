"""Use the same compound-digit observer for all four notebooks and the standard optical outcome rules."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from decoder import cave_number

previous=Path(__file__).resolve().parents[1]/'reconciliation'/'check.py'
spec=spec_from_file_location('cave_optical_receipts',previous)
receipts=module_from_spec(spec)
spec.loader.exec_module(receipts)


class Regions(receipts.Regions):
    @staticmethod
    def number_reader(hud, x, *, corrected=True):
        # Both columns in this experiment use the new frozen external observer.
        return cave_number(hud,x)


def analyze(folder):
    return receipts.analyze(folder,Regions)


def check(folder):
    return receipts.check(folder,Regions)


accepted=receipts.accepted
purchases=receipts.purchases
csv_text=receipts.csv_text
summary=receipts.summary


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders',type=Path,nargs='+')
    for folder in parser.parse_args().folders:
        check(folder)
