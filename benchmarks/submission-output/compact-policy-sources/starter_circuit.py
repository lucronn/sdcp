"""Exercise the compact transport on a fresh four-game public organizer circuit."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
RINGS = HERE.parents[1] / "ring-stacking"
sys.path.insert(0, str(RINGS))
from starters import play, verify

DATE = "2033-05-17"
SALT = "compact-policy-sources-v1"


def check(paths):
    pins = [json.loads((folder / "package.json").read_bytes())["notebook"]
            for folder in (HERE, RINGS / "confirmed-moves")]
    args = dict(books=pins,date=DATE,salt=SALT)
    return verify(paths[0],**args) if len(paths)==1 else play(*paths,**args)


if __name__ == "__main__":
    print(json.dumps(check([Path(arg).resolve() for arg in sys.argv[1:]]),indent=2))
