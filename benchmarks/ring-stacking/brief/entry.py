"""Compare the two hosted Mac copies and Ubuntu downloads on their public practice games."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
BASE = BENCH / "racing-health/visible-bottom"
sys.path[:0] = [str(BENCH / "submission-output/selected-notebook"), str(BENCH / "crate-pushing/goal-check")]
from report import read, summarize
from roster import compare_circuits, read_circuit


def load_entry(path, package, selection):
    release = read(path / "release.json")
    stage = read(path / "stage/stage.json")
    assert all(release[k] == selection[k] for k in ("notebook", "source", "size", "release", "url"))
    assert all(stage[k] == package[k] for k in ("agent", "notebook", "source"))
    assert stage["verified_files"] == 102 and stage["game_assets"] == 62
    assert release["native_helpers"] == package["native_helpers"]
    out = path / "circuit"
    summary = summarize(out, release["notebook"], path / "saves", release["native_helpers"])
    assert summary == read(path / "report.json")
    for item in summary["saves"].values():
        assert item["cells"] == 31 and item["rows"] == [{"game_id": "placeholder", "score": 0.0}]
    sessions = read_circuit(out, release["notebook"], raw=True, practice_date="2026-12-23")
    return sessions, summary


def unpack(root, pin, destination):
    path = root / pin["name"]
    if path.is_file():
        data = path.read_bytes()
    else:
        with urlopen(pin["url"], timeout=45) as response:
            data = response.read()
    assert len(data) == pin["bytes"] and sha256(data).hexdigest() == pin["sha256"]
    with ZipFile(BytesIO(data)) as files:
        files.extractall(destination)


def reply_times(games):
    times = {}
    for name, (turns, _) in games.items():
        values = [row["relay_ms"] for row in turns.values()]
        times[name] = dict(count=len(values), first=values[0], median=median(values),
                           p95=sorted(values)[ceil(len(values) * .95) - 1], maximum=max(values))
    return times


def compare_mac(root):
    previous = read(BASE / "entry-archives.json")["mac"]
    hosted = read(HERE / "hosted.json")
    with TemporaryDirectory() as folder:
        original, current = Path(folder) / "old", Path(folder) / "new"
        unpack(root, previous, original)
        unpack(root, read(HERE / "mac-archive.json"), current)
        original = original / "returned"
        old = read_circuit(original, read(BASE / "hosted.json")["returned_sha256"], practice_date="2026-12-23")
        new = read_circuit(current, hosted["returned_sha256"], practice_date="2026-12-23")
        assert read(current / "practice.json")["source_sha256"] == read(HERE / "package.json")["agent"]
        assert read(current / "practice.json")["practice_seed_salt"] == read(original / "practice.json")["practice_seed_salt"]
        runs = read(current / "gga_run_details.json")["per_game_results"]
        timeouts = {g["game_id"]: g["render_stats"]["input_timeouts"] for g in runs}
        return dict(comparison=compare_circuits(old, new), input_timeouts=timeouts,
                    reply_ms=dict(previous=reply_times(old), current=reply_times(new)))


def compare(root):
    reference = read(BASE / "entry-archives.json")["summary"]
    current = read(HERE / "entry-archive.json")
    games, summary = {}, {}
    for folder, pin in [(BASE, reference), (HERE, current)]:
        with TemporaryDirectory() as temp:
            unpack(root, pin, temp)
            games[folder], summary[folder] = load_entry(
                Path(temp), read(folder / "package.json"), read(folder / "selection.json"))
            if folder == HERE:
                runs = read(Path(temp) / "circuit/gga_run_details.json")["per_game_results"]
                timeouts = {g["game_id"]: g["render_stats"]["input_timeouts"] for g in runs}
                clocks = read(Path(temp) / "gap-clocks.json")
    comparison = {}
    for game, (turns, stats) in games[HERE].items():
        earlier, prior = games[BASE][game]
        assert prior["seed"] == stats["seed"]
        shared = sorted(turns.keys() & earlier.keys())
        images = [f for f in shared if turns[f]["image_sha256"] != earlier[f]["image_sha256"]]
        actions = [f for f in shared if any(turns[f][k] != earlier[f][k] for k in ("tool", "params"))]
        comparison[game] = dict(
            shared=len(shared), different_pictures=images, different_moves=actions,
            previous_result=prior["value"], current_result=stats["value"], unit=stats["unit"],
            input_timeouts=timeouts[game], complete_delivery=stats["clean"],
        )
    return dict(summary=summary[HERE], comparison=comparison, preceding_replies=clocks,
                reply_ms=dict(previous=reply_times(games[BASE]), current=reply_times(games[HERE])))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="Reuse local zip files when present")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    result = dict(mac=compare_mac(args.directory), ubuntu=compare(args.directory))
    print(json.dumps(result, indent=2, allow_nan=False))
