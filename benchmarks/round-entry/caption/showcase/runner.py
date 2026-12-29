"""Read the frozen runner's measurements during the first 3.4 seconds of camera replay."""
from argparse import ArgumentParser
from hashlib import sha256
from inspect import getsourcelines
import json
from math import isclose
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
    card = result["games"]["runner"]["players"]["trial"]
    assert digest(LAB / "registration.json") == result["registration"]
    assert card["notebook"] == plan["books"]["trial"]
    assert card["agent"] == plan["agents"]["trial"]["agent.py"]
    for filename, pin in plan["agents"]["trial"].items():
        assert digest(MODULES / filename) == pin
    for filename in ("turns.jsonl", "camera-requests.jsonl", "pictures.json"):
        assert digest(CAMERA / filename) == card["evidence"][filename]

    sys.path[:0] = [str(MODULES), str(KIT)]
    import agent
    from gga.protocol import Observation, tools, validate

    assert Path(agent.__file__).parent == MODULES
    reader = run_path(str(READER), init_globals=dict(args=SimpleNamespace(lab=LAB), Observation=Observation))
    turns = [json.loads(line) for line in (CAMERA / "turns.jsonl").read_bytes().splitlines()]
    requests = [json.loads(line) for line in (CAMERA / "camera-requests.jsonl").read_bytes().splitlines()]
    lines, start = getsourcelines(agent.Runner.decide)
    ascent_line, = (start + i for i, line in enumerate(lines) if "lead = max(lead, min(.35" in line)
    thumbnail_sizes = set()

    def observe(frame, event, value):
        if frame.f_code is not agent.Runner.decide.__code__:
            return None
        if event == "call":
            thumbnail_sizes.add(frame.f_locals["image"].size)
            row["runner_called"] = True
            row["prior_speed"] = frame.f_locals["self"].speed
        elif event == "line" and frame.f_lineno == ascent_line:
            row["body_width_lead"] = True
        elif event == "return":
            state = frame.f_locals
            row["pending"] = bool(state["pending"])
            if state["scene"] is not None:
                row["floor"], row["boxes"], row["lower_track"] = state["scene"]
            if state.get("candidates"):
                # This interval has exactly one approaching obstacle. Verify
                # correspondence before associating any measured gap or speed.
                (contact, speed, crossing, height), = state["candidates"]
                actor = state["actor"]
                obstacle, = [b for b in state["boxes"] if b != actor]
                raw_speed, = state["matches"]
                assert obstacle[3] - obstacle[1] == height
                assert obstacle[0] - actor[2] == state["gap"]
                assert isclose(contact * speed, state["gap"])
                assert isclose(crossing * speed, obstacle[2] - obstacle[0] + state["aw"])
                row.update(actor=actor, obstacle=obstacle, gap=state["gap"], raw_speed=raw_speed,
                           speed=speed, contact_s=contact, crossing_s=crossing,
                           contact_frame=row["frame"] + contact * fps)
            if "wait" in state:
                assert state["contact"] == row["contact_s"]
                row.update(lead_s=state["lead"], wait_frames=state["wait"])
                assert row["wait_frames"] == round((row["contact_s"] - row["lead_s"]) * fps) - grid
                assert (value[0] == "sequence") == (row["wait_frames"] < grid)
        return observe

    player = agent.Agent()
    fps, grid = plan["fps"], plan["grid"]
    decisions = []
    for index, turn in enumerate(turns):
        if turn["seconds"] > 3.4:
            break
        n = turn["frame"]
        obs = reader["packet"]("runner", n, "trial")
        assert obs.last_action == turn["previous"] and obs.elapsed_s == turn["seconds"]
        assert sha256(obs.image).hexdigest() == turn["image_sha256"]
        assert (turn["fps"], turn["grid_frames"]) == (fps, grid)
        next_fields = requests[index + 1]["fields"]
        receipt = next_fields["last_action"]
        assert receipt == turns[index + 1]["previous"] and receipt["tool"] == turn["tool"]
        assert receipt["ok"] and n < receipt["run_frame"] <= receipt["frame"] == n + grid
        row = dict(frame=n, seconds=obs.elapsed_s, tool=turn["tool"], params=turn["params"],
                   receipt=receipt, held_keys=obs.held["keys"], program_left_s=obs.program_left_s,
                   runner_called=False, pending=None, floor=None, boxes=[], lower_track=None,
                   actor=None, obstacle=None, gap=None, speed=None, raw_speed=None, prior_speed=None,
                   contact_s=None, contact_frame=None, crossing_s=None, body_width_lead=False,
                   lead_s=None, wait_frames=None, press_frame=None, release_frame=None)
        size = obs.info["width"], obs.info["height"]
        previous = sys.gettrace()
        sys.settrace(observe)
        try:
            action = player.step(obs, tools(*size))
        finally:
            sys.settrace(previous)
        params = validate(action.tool, action.params, *size)
        assert (action.tool, params) == (row["tool"], row["params"]), n
        if action.tool == "sequence":
            tap, = [step for step in next_fields["program"] if step["keys"] == ["Space"]]
            row["press_frame"], row["release_frame"] = tap["start_frame"], tap["end_frame"]
            assert row["press_frame"] == n + grid + row["wait_frames"]
            assert row["release_frame"] - row["press_frame"] == params["steps"][1]["duration_frames"]
        decisions.append(row)

    thumbnail_size, = thumbnail_sizes
    assert len(decisions) == 17 and decisions[-1]["frame"] == 68
    events = [event for event in card["events"] if event["frame"] <= decisions[-1]["frame"]]
    for event in events:
        jump, = [d for d in decisions if d["frame"] == event["request"]]
        assert (event["effect"], event["params"]) == (jump["press_frame"], jump["params"])
    return dict(notebook_sha256=card["notebook"], registration_sha256=result["registration"],
                turns_sha256=card["evidence"]["turns.jsonl"], fps=fps, grid_frames=grid, size=size,
                thumbnail_size=thumbnail_size, geometry_units="thumbnail pixels, left/top/right/bottom",
                speed_units="thumbnail pixels per second", verified_actions=len(decisions),
                decisions=decisions, visible_score_events=events)


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Run python -I -B runner.py")
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "rematch", "kit", "output"):
        parser.add_argument(name, type=lambda text: Path(text).resolve())
    args = parser.parse_args()
    MODULES, LAB, KIT = args.modules, args.rematch, args.kit
    CAMERA = LAB / "pairs/runner-trial"
    report = replay()
    with args.output.open("x") as output:
        json.dump(report, output, indent=2, allow_nan=False)
    print(report["verified_actions"], "actions verified")
