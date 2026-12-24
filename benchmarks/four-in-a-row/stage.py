"""Stage an unmodified offline column game with the pinned public contest gateway."""

from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256, sha384
from io import BytesIO
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
PINS = HERE.parent / "submission-output/public-roster/hosted-linux/inputs.json"
GAMES = {
    "development": {
        "repo": "BanhmiDev/connect-four-js",
        "revision": "ad421c5dc509dea820b743a6cf3cd3adb078e426",
        "archive": "8ed58d89fb83c8150c99d8435e387c885535bc130cce5da1dc23aa6820b02237",
        "entry": "plain/alphabeta/index.html",
        "viewport": [1000, 800],
        "files": ("LICENSE.md", "plain/alphabeta/"),
    },
    "transfer": {
        "repo": "marcomelilli/four-in-a-row-js-minimax",
        "revision": "875faeaeb266900d6e95ef5181f75664a5ea6a05",
        "archive": "b5fcf4a090bd1c30244348ea3bfe49043d65ecb66c08d61e62c338d678a7af66",
        "entry": "index.html",
        "viewport": [1200, 900],
        "files": (
            "LICENSE",
            "index.html",
            "game.js",
            "config.js",
            "board.js",
            "minimax.js",
            "connectfour.css",
            "lib/",
        ),
    },
}

GOAL = "Play against the computer. Connect four of your discs horizontally, vertically or diagonally before the opponent does."
CONTROLS = "Click a column to drop one disc into its lowest empty space. Take your turn on the empty board and after each computer reply. Keep the default settings."


def stage(kit, output, course, *, upstream_cdn=False):
    game = GAMES[course]
    repo, rev = game["repo"], game["revision"]
    url = f"https://codeload.github.com/{repo}/tar.gz/{rev}"
    with urlopen(url, timeout=45) as response:
        data = response.read()
    if sha256(data).hexdigest() != game["archive"]:
        raise ValueError("The original game archive differs")
    output.mkdir(parents=True, exist_ok=False)
    for name, expected in json.loads(PINS.read_bytes())["files"].items():
        if name.startswith(("gga/", "kaggle_evaluation/")):
            source = (kit / name).read_bytes()
            if sha256(source).hexdigest() != expected:
                raise ValueError(f"Organizer source differs: {name}")
            target = output / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source)
    assets = output / "assets/columns"
    files = {}
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
        for item in archive.getmembers():
            prefix = repo.split("/")[1] + "-" + rev + "/"
            if not item.isfile() or not item.name.startswith(prefix):
                continue
            name = item.name[len(prefix) :]
            if not any(
                name == pattern or (pattern.endswith("/") and name.startswith(pattern))
                for pattern in game["files"]
            ):
                continue
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("Invalid upstream path")
            contents = archive.extractfile(item).read()
            target = assets / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(contents)
            files[name] = sha256(contents).hexdigest()
    if game["entry"] not in files:
        raise ValueError("The original game entry is missing")
    info = dict(
        title="Practice board",
        genre="Board",
        entry="columns/" + game["entry"],
        published=False,
        description=GOAL,
        controls=CONTROLS,
    )
    (output / "games.json").write_text(
        json.dumps(
            dict(
                default_minutes=0.5,
                default_viewport=game["viewport"],
                games={"columns": info},
            ),
            indent=2,
        )
        + "\n"
    )
    receipt = dict(
        repo=repo, revision=rev, original_archive=sha256(data).hexdigest(), files=files
    )
    if course == "transfer" and not upstream_cdn:
        link = "https://code.jquery.com/jquery-3.2.1.slim.min.js"
        html = assets / game["entry"]
        page = html.read_bytes()
        distribution = (
            "https://cdn.jsdelivr.net/npm/jquery@3.2.1/dist/jquery.slim.min.js"
        )
        with urlopen(distribution, timeout=30) as response:
            jquery = response.read()
        integrity = b"sha384-" + b64encode(sha384(jquery).digest())
        if page.count(link.encode()) != 1 or integrity not in page:
            raise ValueError("The archived page does not authenticate this dependency")
        path = "lib/jquery-3.2.1.slim.min.js"
        (assets / path).write_bytes(jquery)
        html.write_bytes(page.replace(link.encode(), path.encode()))
        receipt["offline_mirror"] = dict(
            url=link,
            distribution=distribution,
            path=path,
            sha256=sha256(jquery).hexdigest(),
            page_sha256=sha256(html.read_bytes()).hexdigest(),
        )
    (output / "stage.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("course", choices=GAMES)
    parser.add_argument(
        "--upstream-cdn",
        action="store_true",
        help="Retain the original external script URL",
    )
    args = parser.parse_args()
    stage(args.kit, args.output, args.course, upstream_cdn=args.upstream_cdn)
