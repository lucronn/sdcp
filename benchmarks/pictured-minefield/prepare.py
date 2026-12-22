"""Mount an unchanged upstream game alongside a verified copy of the organizer SDK."""

import argparse
import json
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent


def prepare(sdk, dest, archive=None):
    fixture = json.loads((HERE / "fixture.json").read_bytes())
    pins = json.loads(
        (
            HERE.parent / "submission-output/public-roster/hosted-linux/inputs.json"
        ).read_bytes()
    )
    url = "https://codeload.github.com/{repository}/tar.gz/{revision}".format(**fixture)
    if archive is None:
        with urlopen(url, timeout=60) as response:
            raw = response.read()
    else:
        raw = archive.read_bytes()
    assert sha256(raw).hexdigest() == fixture["archive"]
    dest.mkdir(parents=True, exist_ok=False)
    for name, expected in pins["files"].items():
        if not name.startswith(("gga/", "kaggle_evaluation/")):
            continue
        data = (sdk / name).read_bytes()
        assert sha256(data).hexdigest() == expected, name
        output = dest / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
    with tarfile.open(fileobj=BytesIO(raw)) as tar:
        files = {m.name.partition("/")[2]: m for m in tar if m.isfile()}
        for name, expected in fixture["files"].items():
            data = tar.extractfile(files[name]).read()
            assert sha256(data).hexdigest() == expected, name
            output = dest / "assets/field" / name
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(data)
    (dest / "games.json").write_text(json.dumps(fixture["registry"], indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sdk", type=Path)
    cli.add_argument("destination", type=Path)
    cli.add_argument("--archive", type=Path)
    args = cli.parse_args()
    prepare(args.sdk, args.destination, args.archive)
