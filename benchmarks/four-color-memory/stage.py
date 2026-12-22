"""Stage the pinned browser game alongside an extracted organizer kit."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen

REVISION = "c617a162eef46b5817b7e7ed59f50ae7aefe4fab"
ARCHIVE = "6100403560291db31c6b56bfe1aea8dff6cb81e73c50662571705b70ff3e0345"
URL = f"https://codeload.github.com/sergiss/simon/tar.gz/{REVISION}"
DESCRIPTION = "Watch the colored pads flash. Repeat each sequence in order as it grows."
CONTROLS = "Click the center to start. Click the colored pads in the order they flashed."
PAD_CONTROLS = "Click the yellow pad to begin. Click the colored pads in the order they flashed."
SDK_PINS = Path(__file__).resolve().parents[1] / "submission-output/public-roster/hosted-linux/inputs.json"


def stage(sdk, output, *, pad_start=False):
    with urlopen(URL, timeout=30) as response:
        archive = response.read()
    if sha256(archive).hexdigest() != ARCHIVE:
        raise ValueError("Unexpected upstream game archive")
    output.mkdir(parents=True, exist_ok=False)
    for name, expected in json.loads(SDK_PINS.read_bytes())["files"].items():
        if not name.startswith(("gga/", "kaggle_evaluation/")):
            continue
        contents = (sdk / name).read_bytes()
        if sha256(contents).hexdigest() != expected:
            raise ValueError(f"Unexpected organizer file: {name}")
        (output / name).parent.mkdir(parents=True, exist_ok=True)
        (output / name).write_bytes(contents)
    with TemporaryDirectory() as temporary:
        with tarfile.open(fileobj=BytesIO(archive)) as game:
            game.extractall(temporary, filter="data")
        shutil.copytree(Path(temporary) / f"simon-{REVISION}", output / "assets" / "wheel")
    game = dict(title="Practice memory game", genre="Memory", entry="wheel/index.html",
                published=False, description=DESCRIPTION, controls=PAD_CONTROLS if pad_start else CONTROLS)
    catalog = dict(default_minutes=0.5, default_viewport=[720, 720], games={"wheel": game})
    (output / "games.json").write_text(json.dumps(catalog, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pad-start", action="store_true", help="Use the revised start instruction")
    args = parser.parse_args()
    stage(args.sdk, args.output, pad_start=args.pad_start)
