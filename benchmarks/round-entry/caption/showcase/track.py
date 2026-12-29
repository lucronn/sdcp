"""Replay the first ten seconds of the frozen trial and export its observed motion fits."""
from argparse import ArgumentParser
from hashlib import sha256
from inspect import getsourcelines
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
READER = HERE.parents[1] / "ground/test_board.py"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay():
    plan = json.loads((LAB / "registration.json").read_bytes())
    result = json.loads((LAB / "results.json").read_bytes())
    card = result["games"]["aim"]["players"]["trial"]
    assert digest(LAB / "registration.json") == result["registration"]
    assert card["notebook"] == plan["books"]["trial"]
    assert card["agent"] == plan["agents"]["trial"]["agent.py"]
    for filename, pin in plan["agents"]["trial"].items():
        assert digest(MODULES / filename) == pin
    for filename in ("turns.jsonl", "camera-requests.jsonl", "pictures.json"):
        assert digest(CAMERA / filename) == card["evidence"][filename]

    sys.path[:0] = [str(MODULES), str(KIT)]
    import agent
    import targeting
    from gga.protocol import Observation, tools, validate

    assert Path(agent.__file__).parent == Path(targeting.__file__).parent == MODULES
    reader = run_path(str(READER), init_globals=dict(args=SimpleNamespace(lab=LAB), Observation=Observation))
    turns = [json.loads(line) for line in (CAMERA / "turns.jsonl").read_bytes().splitlines()]
    requests = [json.loads(line) for line in (CAMERA / "camera-requests.jsonl").read_bytes().splitlines()]
    lines, start = getsourcelines(targeting.tracks)
    append_line, = (start + i for i, line in enumerate(lines) if "fits.append(" in line)

    def observe(frame, event, value):
        code = frame.f_code
        if event == "call":
            if code in (targeting.intercept.__code__, targeting.target_action.__code__):
                frame.f_trace_lines = False
                return observe
            if code is targeting.tracks.__code__ and frame.f_back.f_code is targeting.intercept.__code__:
                return observe
            return None
        if code is targeting.tracks.__code__ and event == "line" and frame.f_lineno == append_line:
            # Capture the exact fit being accepted. Generator locals at yield
            # might otherwise refer to a later, rejected correspondence.
            fit = frame.f_locals
            scene = frame.f_back.f_locals
            role = "target" if fit["sightings"] is scene["sightings"] else "avoid"
            assert fit["points"][-1] == (fit["x"], fit["y"])
            row["tracks"].append(dict(
                role=role, center=fit["points"][-1], diameter=fit["diameter"],
                points=list(fit["points"]), velocity=[fit["vx"], fit["vy"]],
                forecast=(fit["aim_x"], fit["aim_y"]), lead_frames=fit["delay"]))
        if code is targeting.intercept.__code__ and event == "return":
            scene = frame.f_locals
            assert not row["sample_frames"] and len(scene["hazards"]) == 1
            row["sample_frames"] = list(scene["times"])
            row["regions"] = dict(target=scene["sightings"][-1], avoid=scene["hazards"][0][-1])
            row["intercept"] = value
        if code is targeting.target_action.__code__ and event == "return" and row["sample_frames"]:
            intent = frame.f_locals["intent"]
            excluded, = intent.excluded
            row["colors"] = dict(target=intent.color, avoid=excluded)
            for track in row["tracks"]:
                track["color"] = row["colors"][track["role"]]
                track["selected"] = track["role"] == "target" and track["forecast"] == row["intercept"]
        return observe

    player = agent.Agent()
    decisions = []
    for index, turn in enumerate(turns):
        if turn["seconds"] > 10:
            break
        n = turn["frame"]
        obs = reader["packet"]("aim", n, "trial")
        assert obs.last_action == turn["previous"] and obs.elapsed_s == turn["seconds"]
        assert sha256(obs.image).hexdigest() == turn["image_sha256"]
        receipt = requests[index + 1]["fields"]["last_action"]
        assert receipt == turns[index + 1]["previous"] and receipt["tool"] == turn["tool"]
        assert receipt["ok"] and n < receipt["run_frame"] <= receipt["frame"] == turns[index + 1]["frame"]
        row = dict(frame=n, seconds=obs.elapsed_s, tool=turn["tool"], params=turn["params"],
                   receipt=receipt, sample_frames=[], colors={}, regions={}, tracks=[], intercept=None)
        size = obs.info["width"], obs.info["height"]
        previous = sys.gettrace()
        sys.settrace(observe)
        try:
            action = player.step(obs, tools(*size))
        finally:
            sys.settrace(previous)
        params = validate(action.tool, action.params, *size)
        assert (action.tool, params) == (row["tool"], row["params"]), n
        if row["sample_frames"]:
            assert row["sample_frames"] == [round(t * turn["fps"]) for t, _ in obs.frames]
            chosen = [track for track in row["tracks"] if track["selected"]]
            assert len(chosen) == int(action.tool == "click")
            if chosen:
                assert chosen[0]["forecast"] == (params["x"], params["y"])
        decisions.append(row)
    assert len(decisions) == 50 and decisions[-1]["frame"] == 200
    return dict(notebook_sha256=card["notebook"], registration_sha256=result["registration"],
                turns_sha256=card["evidence"]["turns.jsonl"], fps=plan["fps"], size=size,
                verified_actions=len(decisions), decisions=decisions)


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Run python -I -B track.py")
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "rematch", "kit", "output"):
        parser.add_argument(name, type=lambda text: Path(text).resolve())
    args = parser.parse_args()
    MODULES, LAB, KIT = args.modules, args.rematch, args.kit
    CAMERA = LAB / "pairs/aim-trial"
    report = replay()
    with args.output.open("x") as output:
        json.dump(report, output, indent=2, allow_nan=False)
    print(report["verified_actions"], "actions verified")
