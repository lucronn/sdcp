"""Build the exact merge-face notebook from its preceding public source."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BINDINGS = HERE.parents[1] / "worded-game-starts/direction-bindings"
if __name__ == "__main__":
    build = run_path(str(BINDINGS / "build.py"))["build"]
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:]), parent=BINDINGS/"sentences", study=HERE,
                patch_name="reader.patch", test_name="test_merge_face_readings.py"))
