"""Record the revised notebook and the first ring player on the same public requests."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from starters import play, verify

DATE = "2033-05-11"
SALT = "ring-receipts-starters-v1"


def compare(paths):
    pins = [json.loads((folder / "package.json").read_bytes())["notebook"]
            for folder in (HERE, HERE.parent)]
    options = dict(books=pins, date=DATE, salt=SALT)
    if len(paths) == 1:
        return verify(paths[0], **options)
    return play(*paths, **options)


if __name__ == "__main__":
    print(json.dumps(compare([Path(arg).resolve() for arg in sys.argv[1:]]), indent=2))
