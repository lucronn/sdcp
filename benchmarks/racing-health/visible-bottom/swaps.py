"""Recreate the two camera inputs and every subset of three color exchanges."""
from functools import partial
from hashlib import sha256
from itertools import combinations, islice
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stripe-followup"))
from first_split import CameraPath, ORIGINAL, SCORES, camera_turns, inspect, paired_cameras, read

BASE = HERE.parents[1] / "odd-color-tiles/faint-colors"


def observations():
    from kaggle_evaluation.core.relay import Client

    manifest = read(ORIGINAL / "crash/off_line-archive.json")
    with paired_cameras(manifest) as archive:
        folder = CameraPath(archive, at="selected/off_line/")
        assert read(folder / "practice.json")["notebook_sha256"] == read(BASE / "package.json")["notebook"]
        turns = camera_turns(folder, 2999, partial(Client.serialize_request, None))
        return list(islice(turns, 16))


def measure(source, package, turns):
    sys.path.insert(0, str(source))
    sys.modules.pop("agent", None)
    import agent
    from gga.protocol import Observation

    pin = read(package / "package.json")
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pin["agent"]
    driver = agent.Agent()
    for turn, _, request, tools, _ in turns[:-1]:
        action = driver.step(Observation(**request), tools)
        assert [action.tool, action.params] == [turn["tool"], turn["params"]]
    turn, context, request, tools, _ = turns[-1]
    reference = read(SCORES / "first-split.json")
    images = {k: (SCORES / (k + "-64.jpg")).read_bytes() for k in ("ubuntu", "mac")}
    assert request["frame"] == reference["frame"] == 64 and request["image"] == images["ubuntu"]
    pixels = [tuple(point) for point in reference["pixels"]]
    assert len(pixels) == 3
    reports = []
    for side, other in (("ubuntu", "mac"), ("mac", "ubuntu")):
        assert sha256(images[side]).hexdigest() == reference["outcomes"][side]["jpeg"]
        board = agent.track_image(images[other])
        for size in range(4):
            for points in combinations(pixels, size):
                row = inspect(driver, request, tools, images[side], board, points)
                reports.append(dict(camera=side, exchanged=points, x=row["x"], y=row["y"],
                                    fill=row["filled"], command=row["command"]))
    if package == BASE:
        assert reports[0]["command"] == [turn["tool"], turn["params"]]
    return dict(notebook=pin["notebook"], prefix=len(turns)-1,
                request=context["wire_sha256"], cases=reports)


def compare(selected, trial, kit):
    sys.path[:0] = [str(selected), str(kit)]
    turns = observations()
    old = measure(selected, BASE, turns)
    new = measure(trial, HERE, turns)
    assert len(old["cases"]) == len(new["cases"]) == 16
    assert old["prefix"] == new["prefix"] == 15
    changed = 0
    for before, after in zip(old["cases"], new["cases"], strict=True):
        assert all(before[k] == after[k] for k in ("camera", "exchanged", "x", "y"))
        assert after["command"] == old["cases"][0]["command"]
        assert before["fill"] - after["fill"] in (0, 11)
        changed += before["command"] != after["command"]
    assert changed == 8
    return dict(selected=old, trial=new, changed_commands=changed, positions_preserved=True)


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
