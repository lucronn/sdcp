"""Build the sentence reader from the first named-key notebook and run its installed suite."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    build = run_path(str(HERE.parent/"build.py"))["build"]
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:]), parent=HERE.parent, study=HERE,
                patch_name="sentences.patch", test_name="test_spoken_directions.py"))
