"""Stage the unmodified game logic with its declared jQuery and font dependencies offline."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
copy_organizer = run_path(str(HERE.parents[2] / "moving-lanes/stage.py"))["copy_organizer"]

REVISION = "cf36595154a307ffd4f440702fa54b7e80a455cf"
JQUERY = "https://ajax.googleapis.com/ajax/libs/jquery/3.7.1/jquery.min.js"
STYLE = "https://fonts.googleapis.com/css?family=Press+Start+2P"
FONT = "https://fonts.gstatic.com/s/pressstart2p/v16/e3t4euO8T-267oIAQAu6jDQyK3nVivY.ttf"
RESOURCES = {
    "upstream.tar.gz": (f"https://codeload.github.com/DG-Expert/The-Simon-Game/tar.gz/{REVISION}", "01e0992c07a0693f1bab096d90226632856225eca819797f65a2e1c148aa4c33"),
    "jquery.min.js": (JQUERY, "fc9a93dd241f6b045cbff0481cf4e1901becd0e12fb45166a8f17f95823f0b1a"),
    "font.css": (STYLE, "95405f0937af219cdd178e388a8750a9553f5b191cde655f9f1ac1e5ca9794f6"),
    "pixel.ttf": (FONT, "e224371fadc3bb5268dbdd23bce33b812b6c0287969a0b7018645c0a07081e73"),
}
CASES = {
    "development": ("Easy Mode", [840,740], "2026-12-24", "independent-development"),
    "desktop": ("Easy Mode", [1280,900], "2026-12-24", "independent-development"),
    "menu-dev": ("Easy Mode", [1280,900], "2026-12-24", "independent-development"),
    "menu-dev-hard": ("Hard Mode", [1280,900], "2026-12-24", "independent-development"),
    "clipped": ("Easy Mode", [840,740], "2026-12-24", "independent-development"),
    "easy": ("Easy Mode", [1366,1000], "2027-07-15", "same-author-july"),
    "hard": ("Hard Mode", [1366,1000], "2027-07-15", "same-author-july"),
    "wide-easy": ("Easy Mode", [1536,1024], "2027-08-20", "same-author-august"),
    "wide-hard": ("Hard Mode", [1536,1024], "2027-08-20", "same-author-august"),
}
GOAL = "Repeat the growing pattern of flashing pads in order."


def controls_for(case):
    label = CASES[case][0]
    if case in ("development","desktop"):
        return f"Click {label}. Press Enter to start. Click the colored pads in order."
    return f"Click {label} to start. Click the colored pads in order."


def resource(name, cache):
    url, expected = RESOURCES[name]
    if cache:
        data = (cache / name).read_bytes()
    else:
        with urlopen(url, timeout=30) as response:
            data = response.read()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Dependency differs from pinned bytes: {name}")
    return data


def stage(case, sdk, output, cache=None, *, viewport=None):
    if viewport is None:
        viewport = CASES[case][1]
    copy_organizer(sdk, output)
    assets = output / "assets"
    with tarfile.open(fileobj=BytesIO(resource("upstream.tar.gz",cache))) as archive:
        archive.extractall(assets,filter="data")
    entry, = assets.glob("*/index.html")
    original = entry.read_bytes()
    for url, name in ((JQUERY, "jquery.min.js"), (STYLE, "font.css")):
        assert original.count(url.encode()) == 1
        original = original.replace(url.encode(),name.encode())
    entry.write_bytes(original)
    for name in ("jquery.min.js","font.css","pixel.ttf"):
        data = resource(name,cache)
        if name == "font.css":
            assert data.count(FONT.encode())==1
            data = data.replace(FONT.encode(),b"pixel.ttf")
        (entry.parent / name).write_bytes(data)
    controls = controls_for(case)
    game = dict(title="Memory game",genre="Memory",published=False,
                entry=entry.relative_to(assets).as_posix(),controls=controls,description=GOAL)
    (output/"games.json").write_text(json.dumps(dict(default_viewport=viewport,default_minutes=.5,
                                                     games={"memory":game}),indent=2)+"\n")


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("case",choices=CASES)
    cli.add_argument("sdk",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--cache",type=Path)
    args=cli.parse_args()
    stage(args.case,args.sdk,args.output,args.cache)
