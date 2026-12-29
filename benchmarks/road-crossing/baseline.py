"""Replay the two previous players on all recorded requests from the stalled road."""
from argparse import ArgumentParser
from contextlib import chdir
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


def run(benchmarks, kit, notebook, folder):
    proof = benchmarks / "first-moves/known"
    archive = proof / "cameras/cross.tar.xz"
    assert sha256(archive.read_bytes()).hexdigest() == "8247fca02a2001ff2f2be9368c06057beb8f35601324157cb6e569da5c0dcc64"
    record = json.loads((proof / "results.json").read_bytes())["games"]["cross"]["players"]["trial"]
    with tarfile.open(archive) as data:
        data.extractall(folder, filter="data")
    camera = folder / "pairs/cross-trial"
    for name, expected in record["evidence"].items():
        assert sha256((camera / name).read_bytes()).hexdigest() == expected
    pin = sha256(notebook.read_bytes()).hexdigest()
    assert pin in ("34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa",
                   "925a276dfa56866262261966720ffab6fee5cbf7d81fff25771e3a545979df10")
    helpers = run_path(str(benchmarks / "board-starts/replay.py"))
    for name, expected in helpers["READERS"].items():
        assert sha256((benchmarks / name).read_bytes()).hexdigest() == expected
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    stage = folder / "player"
    stage.mkdir()
    modules = receipts["restore"](notebook, benchmarks / helpers["CELLS"], stage)
    code = ["".join(c["source"]) for c in json.loads(notebook.read_bytes())["cells"] if c["cell_type"] == "code"]
    with chdir(stage):
        native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(native) == 8 and len(modules) == 34
    sys.path[:0] = [str(stage), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client
    player = Agent()
    wires = sha256()
    read = run_path(str(benchmarks / helpers["CAMERA"]))["camera_turns"]
    calls = 0
    for row, index, fields, tools, _ in read(camera, 149, partial(Client.serialize_request, None)):
        obs = Observation(**fields)
        action = player.step(obs, [ToolSpec(**t) for t in tools])
        args = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
        assert row["tool"] == action.tool == "skip" and row["params"] == args == {}
        wires.update(bytes.fromhex(index["wire_sha256"]))
        calls += 1
    assert calls == record["steps"] == 149 and wires.hexdigest() == record["ordered_requests"]
    return dict(notebook=pin, requests=wires.hexdigest(), matched=calls, skips=calls, lights=record["score"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "notebook"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    with TemporaryDirectory() as tmp, chdir(tmp):
        result = run(**vars(args), folder=Path(tmp))
    print(json.dumps(result, indent=2))
