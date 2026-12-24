"""Put one unmodified, pinned public memory game beside the organizer's SDK."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "moving-lanes"))
from stage import copy_organizer

GAMES = {
    "first": ("GgauravJ05/Simon-Says", "fb7b9eb425595b84ec122b9fbf6263a43492aaaf",
              "6a06a72dfe8daa77270b3177ea0650fc91c3cde5ab43290fc172b8df517e8b2a"),
    "second": ("Rohinsai4529/Simon-game", "d30940acb102e73e68cbfa2ae8d4ae466aba8d82",
               "af3f1955944ec6df63b13965e14c9e853a3e25addeee6e0abcf625005ccdaea7"),
}
CASES = {"development": ("first", [760, 720], "2026-12-24", "four-pads-development"),
         "fresh": ("first", [860, 740], "2027-01-17", "four-pads-january"),
         "transfer": ("second", [840, 720], "2027-02-13", "four-pads-february")}


def stage_game(case, sdk, output):
    name, size, _, _ = CASES[case]
    project, revision, expected = GAMES[name]
    with urlopen(f"https://codeload.github.com/{project}/tar.gz/{revision}", timeout=30) as request:
        data = request.read()
    if sha256(data).hexdigest() != expected:
        raise ValueError("The upstream game differs from its pin.")
    copy_organizer(sdk, output)
    with tarfile.open(fileobj=BytesIO(data)) as source:
        source.extractall(output / "assets", filter="data")
    entry, = (output / "assets").glob("*/index.html")
    game = dict(title="Memory game", genre="Memory", published=False,
                entry=entry.relative_to(output / "assets").as_posix(),
                controls="Press any key to start. Click the colored pads in order.",
                description="Watch the new color flash each round. Repeat the entire growing sequence from the beginning.")
    (output / "games.json").write_text(json.dumps(dict(default_minutes=.5, default_viewport=size,
                                                      games={"memory": game}), indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("sdk", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    stage_game(args.case, args.sdk, args.output)
