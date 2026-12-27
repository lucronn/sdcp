"""Compare two frozen notebooks on the organizer's original and square ring boards."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH))
from stage import stage
from verify import CASES, verify

from evidence import SQUARE


def run(project, sdk, original, revised, dest):
    dest.mkdir(parents=True, exist_ok=False)
    pins = {name: json.loads((folder / "package.json").read_bytes())["notebook"]
            for name, folder in (("original", BENCH), ("revised", HERE))}
    books = {"original": original, "revised": revised}
    for name, book in books.items():
        if sha256(book.read_bytes()).hexdigest() != pins[name]:
            raise ValueError(f"Unexpected {name} notebook")
    cases = [("four", ("revised",)), ("square", ("original", "revised"))]
    for case, roles in cases:
        kit = dest / ("kit-" + case)
        stage(sdk, dest / "upstream.tgz", kit, "four")
        if case == "square":
            manifest_path = kit / "games.json"
            manifest = json.loads(manifest_path.read_bytes())
            manifest["default_viewport"] = [760, 760]
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        settings = CASES["four"] if case == "four" else SQUARE
        seconds, _, date, salt = settings
        for role in roles:
            prefix = role + "-" + case
            game = dest / prefix
            with (dest / (prefix + ".log")).open("x") as log:
                subprocess.run([sys.executable, "-B", BENCH.parent / "unfamiliar-paddle/play.py",
                                project, kit, books[role], game, "board", "--day", date,
                                "--seed-salt", salt, "--minutes", str(seconds / 60)],
                               stdout=log, stderr=subprocess.STDOUT, check=True)
            score = verify(game, case, pins[role], settings=settings)
            (dest / (prefix + ".json")).write_text(json.dumps(score, indent=2) + "\n")
            print(prefix, score["game_drops"], score["first_final_s"], score["complete_schedule"], flush=True)


if __name__ == "__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
