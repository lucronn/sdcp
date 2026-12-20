"""Prepare or verify the two registered practice boards using the original referee."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def registry(setting):
    return {
        "default_minutes": 3,
        "default_viewport": setting["info"]["viewport"],
        "games": {setting["id"]: setting["info"]},
    }


def verify(directory, setting, source):
    asset = directory / "assets" / setting["info"]["entry"]
    assert sha256(asset.read_bytes()).hexdigest() == source["asset_sha256"]
    files = {
        p.relative_to(directory).as_posix(): sha256(p.read_bytes()).hexdigest()
        for module in ("gga", "kaggle_evaluation")
        for p in (directory / module).rglob("*.py")
    }
    assert len(files) == source["organizer_source_files"]
    manifest = sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert manifest == source["source_manifest_sha256"]
    assert json.loads((directory / "games.json").read_bytes()) == registry(setting)
    return {
        "organizer_python_files": len(files),
        "source_manifest": manifest,
        "game_asset": source["asset_sha256"],
        "registry": registry(setting),
    }


def prepare(organizer, asset, output, setting, source):
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as temp:
        kit = Path(temp) / "kit"
        (kit / "assets").mkdir(parents=True)
        shutil.copy2(asset, kit / "assets" / setting["info"]["entry"])
        for name in ("gga", "kaggle_evaluation"):
            shutil.copytree(
                organizer / name,
                kit / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        (kit / "games.json").write_text(json.dumps(registry(setting), indent=2) + "\n")
        checked = verify(kit, setting, source)
        kit.rename(output)
    return checked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=("repeat", "fresh"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--from-organizer", type=Path)
    parser.add_argument("--asset", type=Path)
    args = parser.parse_args()
    settings = json.loads((HERE / "protocol.json").read_bytes())["settings"]
    source = json.loads((HERE.parents[1] / "source.json").read_bytes())
    if (args.from_organizer is None) != (args.asset is None):
        parser.error("Supply both --from-organizer and --asset to build a directory.")
    if args.from_organizer is None:
        result = verify(args.directory, settings[args.board], source)
    else:
        result = prepare(
            args.from_organizer,
            args.asset,
            args.directory,
            settings[args.board],
            source,
        )
    print(json.dumps(result, indent=2))
