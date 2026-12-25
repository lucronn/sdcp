"""Shared references for the delayed-camera practice audit."""

from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
OPTICS = (
    HERE.parent
    / "flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader"
)
SHORT = OPTICS / "prepared/short-lines"
PAIRED = SHORT / "paired-views"
RUN = run_path(str(SHORT / "run.py"))
games = RUN["games"]
read = games.read
CASES = RUN["contest_check"].CASES
