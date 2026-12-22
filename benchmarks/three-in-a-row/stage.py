"""Stage the original board and organizer with an offline mirror of the upstream icon font."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REVISION = "df1837f5bd76d963f95328644b832daffd602895"
URL = f"https://codeload.github.com/ramazancetinkaya/tictactoe/tar.gz/{REVISION}"
ARCHIVE = "ce639dae364da51a45a9273011305cdec995dbc679603cee88c0f10c262010c9"
GOAL = "You are X. Place three of your marks in a row, column or diagonal on the 3 by 3 board before the computer lines up three O marks."
CONTROLS = "Use the initial settings. Click an empty square to place your X. If a new round is needed, click New Game."
CASES = {"wide": (960, 800, "2026-12-22", "lines-dec22-wide"),
         "narrow": (440, 760, "2027-02-11", "lines-feb11-narrow")}
ICON_URL = "https://codeload.github.com/twbs/icons/tar.gz/refs/tags/v1.11.3"
ICON_SHA = "2e79f3a5d6561f68eedbb53d946fe280eb11dde9e29879554b53cbf5fbe05397"
ICON_CSS = "font/bootstrap-icons.min.css"
ICON_LINK = "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/" + ICON_CSS
ICON_FILES = (ICON_CSS, "font/fonts/bootstrap-icons.woff", "font/fonts/bootstrap-icons.woff2", "LICENSE")
FILES = ("index.html", "styles.css", "script.js", "LICENSE")
PINS = HERE.parent / "submission-output/public-roster/hosted-linux/inputs.json"


def stage(sdk, archive, out, case, *, mirror_icons=True):
    if not archive.is_file():
        with urlopen(URL, timeout=45) as response:
            contents = response.read()
        if sha256(contents).hexdigest() != ARCHIVE:
            raise ValueError("Unexpected upstream download")
        archive.write_bytes(contents)
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError("Unexpected upstream archive")
    out.mkdir(parents=True, exist_ok=False)
    for name, expected in json.loads(PINS.read_bytes())["files"].items():
        if name.startswith(("gga/", "kaggle_evaluation/")):
            data = (sdk/name).read_bytes()
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"Organizer file differs: {name}")
            target = out/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    assets = out/"assets"/"board"
    assets.mkdir(parents=True)
    with tarfile.open(archive) as game:
        for name in FILES:
            (assets/name).write_bytes(game.extractfile(f"tictactoe-{REVISION}/{name}").read())
    if mirror_icons:
        font = archive.with_name("bootstrap-v1.11.3.tar.gz")
        if not font.is_file():
            with urlopen(ICON_URL, timeout=45) as response:
                data = response.read()
            if sha256(data).hexdigest() != ICON_SHA:
                raise ValueError("Unexpected icon download")
            font.write_bytes(data)
        if sha256(font.read_bytes()).hexdigest() != ICON_SHA:
            raise ValueError("Unexpected icon archive")
        with tarfile.open(font) as icons:
            for name in ICON_FILES:
                target = assets/"icons"/name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(icons.extractfile(f"icons-1.11.3/{name}").read())
        page = assets/"index.html"
        html = page.read_bytes()
        if html.count(ICON_LINK.encode()) != 1:
            raise ValueError("Expected the upstream versioned icon stylesheet once")
        page.write_bytes(html.replace(ICON_LINK.encode(), ("icons/" + ICON_CSS).encode()))
    width, height, _, _ = CASES[case]
    game = dict(title="Practice board", genre="Board", entry="board/index.html", published=False,
                description=GOAL, controls=CONTROLS)
    (out/"games.json").write_text(json.dumps(dict(default_minutes=1/3, default_viewport=[width,height],
                                                 games={"board":game}),indent=2)+"\n")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("sdk","archive","out"):
        cli.add_argument(name, type=Path)
    cli.add_argument("case",choices=CASES)
    cli.add_argument("--original-cdn", action="store_true",
                     help="Reproduce the first control with the upstream external stylesheet URL.")
    args = cli.parse_args()
    stage(args.sdk, args.archive, args.out, args.case, mirror_icons=not args.original_cdn)
