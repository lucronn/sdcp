"""Rebuild the two notebooks from the downloaded public practice source."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "racing-health/steering-timeline"))
from run import DOWNLOAD, prepare

if __name__ == "__main__":
    tag = DOWNLOAD + "stock-practice-labels/"
    prepare(Path(sys.argv[1]).resolve(), source_url=tag+"practice-source.tar.gz",
            source_sha="0e3f8d8d78ef391ae8e638f491308e19c3d2bac7d91c82932e486887fe1f41ae",
            book_url=tag+"sdcp-contest.ipynb", study_dir=HERE,
            patch_file="player.patch", test_file="test_assigned_mark.py", test_name="test_assigned_mark.py",
            test_counts=(594,600))
