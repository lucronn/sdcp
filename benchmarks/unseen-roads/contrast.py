"""Compare the earlier reader on recorded requests up to its first different action."""
from argparse import ArgumentParser
from contextlib import chdir
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json
import sys


EARLIER = "b101fd85f59724d788b992726e6285481234cca351258cf45b3229aa3e1de46a"
CORRECTED = "83d611451a3ca3c2bf31a3060a113caf72aea854decd316bd48c6fb653cb3d6f"


def match(folder, card, camera):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    for file, expected in card["evidence"].items():
        assert sha256((folder / file).read_bytes()).hexdigest() == expected
    player = Agent()
    requests = sha256()
    count = 0
    for row, context, packet, tools, _ in camera(folder, 149, partial(Client.serialize_request, None)):
        obs = Observation(**packet)
        assert obs.frame == 4 * (count + 1)
        action = player.step(obs, [ToolSpec(**tool) for tool in tools])
        params = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
        requests.update(bytes.fromhex(context["wire_sha256"]))
        if (action.tool, params) != (row["tool"], row["params"]):
            difference = dict(frame=obs.frame, recorded=[row["tool"], row["params"]],
                              earlier=[action.tool, params])
            return dict(matched=count, requests=requests.hexdigest(), difference=difference)
        count += 1
    assert count == 149 and requests.hexdigest() == card["ordered_requests"]
    return dict(matched=count, requests=requests.hexdigest(), difference=None)


def compare(lab, benchmarks, kit, earlier, registration):
    driver = run_path(str(lab / "circuit.py"))
    read, digest = driver["read"], driver["digest"]
    plan = read(lab / "registration.json")
    result = read(lab / "results.json")
    assert registration == digest(lab / "registration.json") == result["registration"]
    assert all(plan[k] == v for k, v in driver["inputs"](benchmarks, kit).items())
    old = read(benchmarks / "road-crossing/build.json")
    assert digest(earlier) == old["notebook"] == EARLIER
    assert plan["books"]["trial"] == CORRECTED
    helpers = run_path(str(benchmarks / "board-starts/replay.py"))
    for file, expected in helpers["READERS"].items():
        assert digest(benchmarks / file) == expected
    stage = Path.cwd()
    loader = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = loader["restore"](earlier, benchmarks / helpers["CELLS"], stage)
    assert modules == old["files"]
    assert set(modules) == set(plan["agents"]["trial"])
    assert [k for k, v in modules.items() if v != plan["agents"]["trial"][k]] == ["moving_lanes.py"]
    sys.path[:0] = [str(stage), str(kit)]
    code = ["".join(cell["source"]) for cell in read(earlier)["cells"] if cell["cell_type"] == "code"]
    compiled = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(compiled) == 8
    camera = run_path(str(benchmarks / helpers["CAMERA"]))["camera_turns"]
    from moving_lanes import road_instructions

    games = {}
    for name, case in plan["cases"].items():
        brief = case["registry"]
        binding = road_instructions(brief["controls"], brief["description"])
        matches = {}
        for role, book in plan["books"].items():
            card = result["games"][name]["players"][role]
            assert card["notebook"] == book
            matches[role] = match(lab / "pairs" / f"{name}-{role}", card, camera)
        games[name] = dict(earlier_binding=binding, matches=matches)
    loader["loaded_files"](stage, modules, kit)
    return dict(registration=registration, earlier=EARLIER, corrected=CORRECTED, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("lab", "benchmarks", "kit", "earlier"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    cli.add_argument("registration")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        result = compare(**vars(args))
    print(json.dumps(result, indent=2, allow_nan=False))
