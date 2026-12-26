"""Compare one verified 3×3 keyboard, one 4×4 line-click game, and the four starter cameras."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"rectangular-boards"))
from controls import compare

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("square","clicks","stock","kit","selected","trial","output"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    a=cli.parse_args()
    compare(a.square,a.stock,a.kit,a.selected,a.trial,a.output,study=HERE,clicks=a.clicks)
