"""Replay both current notebooks against the released cameras of four earlier maze comparisons."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def digest(file):
    with file.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def check_camera(folder, road, assets, scratch):
    archive = folder / (road + "-cameras.tar.zst")
    entry = assets[archive.name]
    archive = archive.resolve(strict=True)
    assert digest(archive) == entry["sha256"] and archive.stat().st_size == entry["bytes"]
    prefix = road + "-released/"
    source = folder / (road + "-released")
    if not (source / "decision-pictures").is_dir():
        subprocess.run(["tar", "--zstd", "-xf", archive, "-C", scratch], check=True)
        source = Path(scratch) / source.name
    expected = {}
    with subprocess.Popen(["zstd", "-dc", archive], stdout=subprocess.PIPE) as dec:
        with tarfile.open(fileobj=dec.stdout, mode="r|") as tar:
            visited = {}
            for member in tar:
                if member.isdir():
                    continue
                name = member.name.removeprefix("./")
                if member.islnk():
                    value = visited[member.linkname.removeprefix("./")]
                else:
                    assert member.isfile()
                    value = file_digest(tar.extractfile(member), "sha256").hexdigest()
                visited[name] = value
                if name.startswith(prefix):
                    local = name.removeprefix(prefix)
                    assert digest(source / local) == value
                    expected[local] = value
        dec.stdout.read()
        assert dec.wait() == 0
    assert set(expected) == {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    return source


def compare(history, stages, study=HERE):
    assets = json.loads((HERE.parent / "archives.json").read_bytes())
    pins = json.loads((study / "builds.json").read_bytes())
    data = {}
    for road in ("january", "august", "february", "march"):
        folder = history / ("dedicated" if road == "january" else road)
        with TemporaryDirectory() as scratch:
            camera = check_camera(folder, road, assets, scratch)
            recorded = json.loads((camera / "practice.json").read_bytes())
            reports = {}
            for role in ("released", "trial"):
                stage = stages / role
                run = json.loads(subprocess.check_output([sys.executable, HERE.parent / "replay_controls.py",
                                                          stage / "source", stage / "kit", camera]))
                assert run["agent"] == pins["release" if role == "released" else role]["agent"]
                reports[role] = run
        data[road] = {"archive": assets[road + "-cameras.tar.zst"], "original_notebook": recorded["notebook_sha256"],
                      "original_seconds": recorded["game_s"], "decisions": reports}
        print(road, {r: v["matched_before_change"] for r, v in reports.items()}, flush=True)
    return data


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("historical_games", type=Path)
    p.add_argument("stages", type=Path)
    p.add_argument("--write", action="store_true")
    p.add_argument("--study", type=Path, default=HERE)
    a = p.parse_args()
    result = compare(a.historical_games.resolve(), a.stages.resolve(), a.study)
    dest = a.study / "earlier-cameras.json"
    if a.write:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(dest.read_bytes())
