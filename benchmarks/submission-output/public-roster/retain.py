"""Retain the stock rehearsal's original output and verify the public assets it used."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory


def digest(path):
    with path.open("rb") as stream:
        checksum = sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def retain(proof, notebook, data, launcher, output):
    if output.exists():
        raise FileExistsError(output)
    registry = data / "games.json"
    manifest = data / "assets.sha256"
    entry = json.loads((proof / "participant/entry.json").read_bytes())
    identity = digest(notebook)
    if entry["notebook_sha256"] != identity:
        raise ValueError("The notebook differs from the participant receipt")
    cells = [
        c["id"]
        for c in json.loads(notebook.read_bytes())["cells"]
        if c["cell_type"] == "code"
    ]
    checks = {}
    root = (data / "assets").resolve()
    for line in manifest.read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        asset = (root / name).resolve()
        if (
            not asset.is_relative_to(root)
            or name in checks
            or digest(asset) != expected
        ):
            raise ValueError(f"Asset mismatch: {name}")
        checks[name] = expected
    if not checks:
        raise ValueError("The organizer asset manifest is empty")
    files = [
        registry,
        manifest,
        data / "kaggle_evaluation/gga_gateway.py",
        data / "kaggle_evaluation/gga/gga_inference_server.py",
        data / "gga/lockstep.py",
    ]
    kit = {str(path.relative_to(data)): digest(path) for path in files}
    kit.update({"rehearse.py": digest(launcher), "verified_game_assets": len(checks)})
    with TemporaryDirectory(dir=output.parent) as temp:
        dest = Path(temp) / "receipt"
        for name, names in (
            ("save-competition", ("entry.json", "submission.parquet")),
            ("save-dataset", ("entry.json", "submission.parquet")),
            ("participant", ("entry.json", "process.log")),
            (
                "gateway",
                (
                    "gga_run_details.json",
                    "result.json",
                    "submission.parquet",
                    "process.log",
                ),
            ),
        ):
            (dest / name).mkdir(parents=True)
            for f in names:
                copyfile(proof / name / f, dest / name / f)
        copyfile(data / "dataset_provenance.json", dest / "provenance.json")
        (dest / "notebook.json").write_text(
            json.dumps(dict(sha256=identity, code_cells=cells), indent=2) + "\n"
        )
        (dest / "kit.json").write_text(json.dumps(kit, indent=2) + "\n")
        dest.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("proof", "notebook", "data", "launcher", "output"):
        parser.add_argument(key, type=Path)
    retain(**vars(parser.parse_args()))
