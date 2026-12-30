"""Change only one captured counter and check the first affected SDK decision."""
from argparse import ArgumentParser
from copy import deepcopy
from io import BytesIO
from itertools import islice
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from PIL import Image, ImageChops


PANEL = "438acb3c15fec515a6ffca6f01763d3ba3531049a02088bfa9527b5c5fd6a18a"
DIGIT = (128, 8, 160, 40)
TAP = ["press_key", {"key": "Space", "hold_ms": 100}]
HOLD = ["press_key", {"key": "Space", "hold_ms": 400}]
SKIP = ["skip", {}]


def erase(pictures, judge, jpegtran, folder):
    """Copy the captured zero without re-encoding the rest of the picture."""
    donor = pictures[109]
    assert judge.read_score(donor) == (0, 0)
    # JPEG block boundaries are 16 pixels apart. Check the tighter digit box
    # independently at full resolution after dropping the aligned blocks.
    path = folder / "zero.jpg"
    blocks = jpegtran(donor, "-crop", "32x48+128+0")
    if not blocks:
        raise RuntimeError("jpegtran could not crop the captured zero")
    path.write_bytes(blocks)
    with Image.open(BytesIO(donor)) as image:
        zero = image.crop(DIGIT)
    erased = {}
    for frame in range(110, 298):
        original = pictures[frame]
        value = 1 if frame < 157 else 6
        assert judge.read_score(original) == (value, 0)
        changed = jpegtran(original, "-drop", "+128+0", str(path))
        if not changed:
            raise RuntimeError(f"Lossless jpegtran -drop failed at frame {frame}")
        assert judge.read_score(changed) == (0, 0)
        with Image.open(BytesIO(original)) as expected, Image.open(BytesIO(changed)) as actual:
            expected.paste(zero, DIGIT)
            assert ImageChops.difference(expected, actual).getbbox() is None, frame
        erased[frame] = changed
    return erased


def decision(player, rows, changes):
    from gga.protocol import Observation, ToolSpec

    agent = player()
    stop = rows[-1][0]["frame"]
    for turn, _, packet, catalog, _ in rows:
        obs = Observation(**deepcopy(packet))
        assert not obs.history
        obs.frames = [(t, changes.get(round(t * 20), jpeg)) for t, jpeg in obs.frames]
        obs.image = obs.frames[-1][1]
        tools = [ToolSpec(**item) for item in catalog]
        start = perf_counter_ns()
        reply = agent.step(obs, tools)
        elapsed = perf_counter_ns() - start
        assert elapsed < 200_000_000, (obs.frame, elapsed)
        assert not reply.meta.get("error") and not agent.unfamiliar.timing.interrupted
        action = [reply.tool, reply.params]
        if obs.frame < stop:
            assert action == [turn["tool"], turn["params"]], (obs.frame, action)
    timing = agent.unfamiliar.timing
    assert timing.launch == stop - 4
    return dict(action=action, plan=list(timing.plan), opening=timing.points.opening,
                previous_peak=timing.scores.get((8, 2)), previous_active=[t for _, t in timing.history])


def inspect(name, judge, rows, players, jpegtran, folder):
    pictures = {round(t * 20): jpeg for _, _, packet, _, _ in rows for t, jpeg in packet["frames"]}
    stop = rows[-1][0]["frame"]
    assert list(pictures) == list(range(1, stop + 1))
    opening = [judge.read_score(pictures[i]) for i in range(stop - 3, stop + 1)]
    variants = {"original": {}}
    if name == "monjum":
        erased = erase(pictures, judge, jpegtran, folder)
        for label, keep in (("zero", ()), ("single", (157,)), ("pair", (157, 158))):
            variants[label] = {i: jpeg for i, jpeg in erased.items() if i not in keep}
        assert opening == [(6, 0), (0, 6), (0, 6), (0, 6)]
    elif name == "froooog":
        assert all(judge.read_score(pictures[i])[0] is None for i in range(60, 99))
        assert opening == [(None, 0), (None, 1), (0, 1), (0, 1)]
    else:
        assert opening == [(0, 0), (3, 0), (7, 0), (10, 0)]

    results = {}
    for label, changes in variants.items():
        old, new = [decision(player, rows, changes) for player in players]
        assert old["action"] == [rows[-1][0]["tool"], rows[-1][0]["params"]]
        assert old["opening"] == new["opening"] and old["previous_active"] == new["previous_active"]
        if changes:
            assert new["previous_active"] == results["original"]["r31"]["previous_active"]
            assert new["opening"] == [0, 0, 0, 0]
        if name == "floater":
            assert old["action"] == SKIP and old["plan"] == [20, 2]
            assert new["action"] == TAP and new["plan"] == [8, 2]
            assert new["opening"] == [0, 3, 7, 10]
        else:
            repeat = name == "monjum" and label in ("original", "pair")
            assert old["previous_peak"] == new["previous_peak"] == (6 if repeat else 0)
            assert old["action"] == HOLD and old["plan"] == [16, 8]
            assert new["action"] == (TAP if repeat else HOLD)
            assert new["plan"] == ([8, 2] if repeat else [16, 8])
        results[label] = dict(edited=len(changes), r30=old, r31=new)
    return dict(decision=stop, prior_replies_matched=len(rows) - 1,
                original_current_and_high=opening, variants=results)


def run(args):
    rounds = args.benchmarks / "round-entry"
    base = rounds / "combined"
    tools = run_path(str(base / "replay.py"))
    judge, plan, prior = tools["panel"](args)
    from evidence import Recordings
    from panel import digest, read
    from registry import encoded

    assert digest(base / "panel.json") == PANEL
    panel = read(base / "panel.json")
    assert panel["notebook"] == prior["notebook"] and panel["build"] == digest(args.build / "build.json")
    candidate = judge.identity(args.candidate / "sdcp-contest.ipynb")
    build = read(args.candidate / "build.json")
    assert build["previous"] == prior["notebook"] and build["notebook"] == candidate["notebook"]
    assert build["files"] == candidate["modules"] and not read(args.candidate / "imports.json")["errors"]
    modules = args.candidate / "modules"
    assert all(digest(modules / k) == v for k, v in build["files"].items())
    assert prior["modules"].keys() == build["files"].keys()
    assert {k for k, v in build["files"].items() if v != prior["modules"][k]} == {"agent.py"}
    sys.path.insert(0, str(modules))
    players = [run_path(str(root / "modules/agent.py"))["Agent"] for root in (args.build, args.candidate)]
    jpegtran = run_path(str(args.benchmarks / "unfamiliar-paddle/camera-storage/pack.py"))["jpegtran"]
    restored = run_path(str(rounds / "tap-response/compare.py"))["restored"]
    archive = Recordings(args.benchmarks)
    args.variant = panel["variant"]
    args.recordings = base / "recordings"
    games = {}
    for name, stop in (("monjum", 300), ("froooog", 100), ("floater", 12)):
        row = panel["games"][name]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            pin, _, selected, source = tools["trajectory"](args, judge, archive, plan["games"][name],
                                                          root, restored)
            card, _, actions = selected
            assert row["source"] == source and row["parent_result"] == pin
            assert row["actions_sha256"] == encoded(actions) and row["scores"] == card["scores"]
            assert row["replay"]["matched"] == card["steps"] == 299
            assert row["replay"]["requests"] == card["ordered_requests"]
            stream = judge.camera(root / source["role"], card["steps"], judge.serialize)
            rows = list(islice(stream, stop // 4))
            assert rows[-1][0]["frame"] == stop
            games[name] = inspect(name, judge, rows, players, jpegtran, root)
            games[name]["requests"] = card["ordered_requests"]
            print(name, stop, "verified", file=sys.stderr, flush=True)
    return dict(panel=PANEL, r30=prior["notebook"], r31=candidate["notebook"],
                counter=dict(box=DIGIT, zero=109, erased=[110, 297], single=[157], pair=[157, 158]),
                games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("build", type=lambda path: Path(path).resolve(), metavar="R30_BUILD")
    cli.add_argument("candidate", type=lambda path: Path(path).resolve(), metavar="R31_BUILD")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(run(cli.parse_args()), indent=2, allow_nan=False))
