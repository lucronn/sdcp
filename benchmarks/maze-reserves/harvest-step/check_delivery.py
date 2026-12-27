"""Check delivery of the released player against its original practice requests and game cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

from trace_departure import HERE, observe, read
from verify_departure import verify_walk
from fresh import load_case, replay_role


def verify_files(released, path, hosted, participant):
    restore = run_path(str(HERE.parent / "visible-charge/last-point/kaggle/records.py"))["restore_notebook"]
    book = path.read_bytes()
    with TemporaryDirectory() as temp:
        copy = Path(temp) / "returned.ipynb"
        restore(released, hosted, copy)
        assert copy.read_bytes() == book
    returned = hosted["returned_sha256"]
    cells = json.loads(book)["cells"]
    assert len(cells) == hosted["source_cells"]
    assert read(participant / "listening.json")["notebook_sha256"] == returned
    modules = {}
    for cell in cells:
        source = "".join(cell["source"])
        if source.startswith("%%writefile "):
            header, body = source.split("\n", 1)
            name = header.split()[1]
            assert Path(name).name == name and name not in modules
            installed = (participant / name).read_bytes()
            assert installed == body.encode()
            modules[name] = sha256(installed).hexdigest()
    return modules


def verify(directory, released, notebook, participant, assets, kit):
    package = read(HERE / "package.json")
    release = package["notebook"]
    controls = read(HERE / "controls.json")
    hosted = read(HERE / "hosted.json")
    wire = read(HERE / "serialization.json")
    assert release == controls["notebook"] == hosted["release_notebook"] == wire["released_sha256"]
    assert hosted["status"] == "COMPLETE" and hosted["source_cells"] == wire["cells"] == 31
    for record in (wire, hosted):
        assert record["competition_sources"] == ["generalist-gaming-agent"] and record["is_private"]
        assert not any(record[k] for k in ("enable_internet", "enable_gpu", "enable_tpu"))
    assert hosted["output"]["rows"] == [{"game_id": "placeholder", "score": 0.0}]
    assert hosted["compiled_helpers_in_output"] == package["native_helpers"]
    returned = hosted["returned_sha256"]
    modules = verify_files(released, notebook, hosted, participant)
    assert modules["agent.py"] == package["agent"]
    assert sorted(p.name for p in participant.glob("*.so")) == package["native_helpers"]

    mixed = controls["mixed"]
    assert read(directory / "preflight.json") == dict(mixed, notebook=wire["upload_sha256"])
    for name, key in (("mixed", "mixed"), ("racing", "racing"), ("instructions", "setup")):
        actual = read(directory / ("returned-" + name + ".json"))
        assert actual == dict(controls[key], notebook=returned)
    short = mixed["unchanged"] + mixed["maze"]["requests"]
    total = short + controls["racing"]["matched"] + controls["setup"]["matched"]
    assert total == controls["compared"] == 19904

    boards = read(HERE / "series-results.json")
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    replay = replay_role("trial", participant, kit, assets, plan, index, HERE, observe)
    assert boards["advance"] and replay.keys() == boards["boards"].keys() == plan["days"].keys()
    games = {}
    for case, result in replay.items():
        rows, _, card, _, name = load_case(case, "trial", plan, index, assets, study=HERE)
        original = boards["boards"][case]
        assert original["trial"] == card and card["notebook"] == release
        assert result["matched"] == card["replies"] and result["first_change"] is None
        assert result["camera_sha256"] == index["files"][name]["sha256"]
        moves = [verify_walk(event, rows) for event in result["decisions"]]
        assert all(step["confirmed"] for step in moves)
        assert json.loads(json.dumps(moves)) == original["departures"]
        games[case] = dict(matched=result["matched"], confirmed=len(moves), camera=result["camera_sha256"])
    return dict(release=release, returned=returned, source_files=modules,
                serialized_replay=short, returned_replay=total,
                differences_with_previous=mixed["maze"]["changes"], practice_mazes=games,
                maze_replies=sum(game["matched"] for game in games.values()),
                confirmed=sum(game["confirmed"] for game in games.values()), passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("directory", "released", "notebook", "participant", "assets", "kit"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    if not __debug__:
        cli.error("Run with verification enabled")
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
