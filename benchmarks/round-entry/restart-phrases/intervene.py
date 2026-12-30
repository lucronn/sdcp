"""Replay AERIALBAR with only the score digit changed, then trace the visible return."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from itertools import islice
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops


HERE = Path(__file__).resolve().parent
SAMPLE = 120
DECISION = 408
DIGIT = (128, 8, 160, 32)


def alter(judge, jpegtran, work, payload, samples):
    """Change the score by copying aligned JPEG blocks from one camera to another."""
    variants = {"original": payload}
    for name, origin, x, value in (("zero", 109, 128, 0), ("six", 158, 128, 6), ("blank", 109, 160, None)):
        block = work / (name + ".jpg")
        block.write_bytes(jpegtran(samples[origin], "-crop", f"32x32+{x}+0"))
        variants[name] = jpegtran(payload, "-drop", "+128+0", str(block))
        assert judge.read_score(variants[name]) == (value, 0)
    assert judge.read_score(payload) == (0, 0)
    # The control has the donor's background. Only the digit may change from that control.
    with Image.open(BytesIO(variants["zero"])) as zero:
        with Image.open(BytesIO(payload)) as original:
            box = ImageChops.difference(original, zero).getbbox()
            assert box[0] >= 127 and box[1] >= 0 and box[2] <= 161 and box[3] <= 33
        for key in ("six", "blank"):
            with Image.open(BytesIO(variants[key])) as image:
                assert ImageChops.difference(zero, image).getbbox()
                image.paste(zero.crop(DIGIT), DIGIT)
                assert ImageChops.difference(zero, image).getbbox() is None
    return variants, box


def probe(rows, replacement):
    import agent
    from gga.protocol import Observation, ToolSpec

    player = agent.Agent()
    for recorded, _, packet, tools, _ in rows:
        obs = Observation(**deepcopy(packet))
        assert not obs.history
        obs.frames = [(t, replacement if round(t * 20) == SAMPLE else data) for t, data in obs.frames]
        obs.image = obs.frames[-1][1]
        answer = player.step(obs, [ToolSpec(**spec) for spec in tools])
        state = player.unfamiliar.timing
        assert not answer.meta.get("error") and state and not state.interrupted
        command = [answer.tool, answer.params]
        if obs.frame < DECISION:
            assert command == [recorded["tool"], recorded["params"]], obs.frame
        if obs.frame == SAMPLE:
            reading = state.number
    assert obs.frame == DECISION and state.count == 2
    return dict(digit=reading, picture=sha256(replacement).hexdigest(), plan=list(state.plan), action=command)


def return_path(judge, recording):
    """Trace the candidate separately from timed server verification."""
    import agent
    from gga.protocol import Observation, ToolSpec

    player = agent.Agent()
    track, origin = [], None
    presses = []
    for row, _, packet, tools, _ in judge.camera(recording, 299, judge.serialize):
        obs = Observation(**packet)
        reply = player.step(obs, [ToolSpec(**s) for s in tools])
        state = player.unfamiliar.timing
        assert not reply.meta.get("error") and state and not state.interrupted
        assert (reply.tool, reply.params) == (row["tool"], row["params"])
        if reply.tool == "press_key":
            presses.append([obs.frame, reply.params["hold_ms"]])
        if state.attempts != 3 or state.plan is None or (state.played and origin is None):
            continue
        found = agent.jump_marker(obs.image, origin)
        assert found is not None
        x, origin = found
        track.append([obs.frame, round(x, 5)])
        if state.played:
            assert reply.tool == "press_key" and reply.params["hold_ms"] == 400
            return dict(positions=track, request=obs.frame, delivered=obs.frame + 4, hold_ms=400,
                        matched_through=obs.frame, prior_presses=presses[:-1])
    raise AssertionError("No sustained press on the measured return")


def verify(args):
    comparison = run_path(str(HERE / "compare.py"))
    previous, report, summary = comparison["baseline"](args)
    _, player = comparison["candidate"](args, previous)
    from panel import digest

    sys.path[:0] = [str(args.r33 / "modules"), str(args.source)]
    import agent
    assert digest(Path(agent.__file__)) == player["modules"]["agent.py"]
    judge = previous.judge
    target = comparison["REMATCH"]
    paired = args.benchmarks / "round-entry/paired-controls"
    jpegtran = run_path(str(args.benchmarks / "unfamiliar-paddle/camera-storage/pack.py"))["jpegtran"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        original, source, _ = previous.registered(target, root, summary)
        assert source == report["games"][target]["source"]
        assert original[0]["scores"]["60"]["points"] == 0
        rows = list(islice(judge.camera(root / source["role"], 299, judge.serialize), DECISION // 4))
        jpeg = rows[SAMPLE // 4 - 1][2]["image"]
        assert rows[SAMPLE // 4 - 1][2]["frame"] == SAMPLE
        monjum = paired / "recordings/monjum"
        assert digest(monjum / "capture.json") == previous.receipt["games"]["monjum"]["source"]["sha256"]
        previous.restored(judge, previous.archive, previous.known["games"]["monjum"],
                          monjum, "r31", root / "donor", previous.r31)
        frames = judge.camera(root / "donor/r31", 299, judge.serialize)
        samples = {round(t * 20): data for _, _, obs, _, _ in islice(frames, 40) for t, data in obs["frames"]}
        photos, border = alter(judge, jpegtran, root, jpeg, samples)
        tests = {name: probe(rows, data) for name, data in photos.items()}
        for name, value in (("original", 0), ("zero", 0), ("six", 6), ("blank", None)):
            test = tests[name]
            assert test["digit"] == value, (name, test)
            expected = ["skip", {}] if value == 0 else ["press_key", {"key": "Space", "hold_ms": 100}]
            assert test["action"] == expected, (name, test)
        result = args.results / target
        fresh = previous.restored(judge, previous.archive, previous.plan["games"][target],
                                  result, "r33", root, player)
        trace = return_path(judge, root / "r33")
        assert trace["request"] > DECISION
        return dict(notebook=player["notebook"], comparison=comparison["COMPARISON"],
                    recording=digest(result / "capture.json"), requests=fresh[0]["ordered_requests"],
                    sample=SAMPLE, decision=DECISION, preceding_matches=len(rows) - 1,
                    donor_zero=109, donor_six=158, original_to_control=border,
                    control_to_test_bounds=DIGIT, variants=tests, measured_return=trace)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "r30", "r31", "r32", "r33", "results"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(verify(cli.parse_args()), indent=2, allow_nan=False))
