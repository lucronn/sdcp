"""Install a pinned, independently authored disc game beside the public organizer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tarfile import open as open_tar
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
COURSES = json.loads((HERE / "courses.json").read_bytes())


def stage(sdk, archive, output, name, viewport=None):
    course = COURSES[name]
    if not archive.is_file():
        url = f"https://codeload.github.com/{course['repo']}/tar.gz/{course['revision']}"
        with urlopen(url, timeout=60) as response:
            archive.write_bytes(response.read())
    if sha256(archive.read_bytes()).hexdigest() != course["sha256"]:
        raise ValueError("Unexpected upstream game archive")
    copy = runpy.run_path(str(HERE.parent / "moving-lanes/stage.py"))["copy_organizer"]
    copy(sdk, output)
    folder = output / "assets/placement"
    prefix = course["repo"].split("/")[1] + "-" + course["revision"]
    with open_tar(archive) as data:
        for name in course["files"]:
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data.extractfile(prefix + "/" + name).read())
    game = dict(entry="placement/index.html", published=False, title="Practice board", genre="strategy",
                description=course["description"], controls=course["controls"])
    (output / "games.json").write_text(json.dumps(dict(default_minutes=1, default_viewport=viewport or course["size"],
                                                       games={"placement": game}), indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("sdk", "archive", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("name", choices=COURSES)
    cli.add_argument("--viewport", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"),
                     help="Override only the practice camera size for a follow-up run")
    stage(**vars(cli.parse_args()))
