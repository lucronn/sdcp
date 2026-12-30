"""Check the actual COUNT decision through its first divergence and exercise recovery separately."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
puzzles = run_path(str(HERE / "puzzles.py"))
replay = run_path(str(HERE.parent / "first-round/replay.py"))
opening = replay["opening"]


def decision(player, record):
    from gga.protocol import ToolSpec

    obs, catalog = record
    tools = [ToolSpec(**item) for item in catalog]
    result = opening["step"](player, (obs, tools), obs["info"]["controls"])
    return opening["physical"](result)


def original(player, history):
    presses = []
    for record in history[:23]:
        frame = record[0]["frame"]
        duration = decision(player, record)
        if duration:
            presses.append([frame, duration])
            if frame > 4:
                break
    assert presses == [[4, 100], [92, 100]], presses
    return presses


def faults(history):
    from agent import Agent

    def damaged(record, fault):
        obs, catalog = deepcopy(record)
        if fault == "missing receipt":
            obs["last_action"] = {}
        elif fault == "refused opening":
            obs["last_action"].update(ok=False, refused=True)
        elif fault == "late delivery":
            obs["last_action"]["frame"] += 4
        elif fault == "new key":
            obs["held"]["keys"] = ["B"]
        elif fault == "wrong clock":
            obs["elapsed_s"] += .05
        elif fault == "different controls":
            obs["info"]["controls"] = "Wait for the light."
        elif fault == "new objective":
            obs["info"]["description"] = "Avoid every key."
        elif fault == "missing tool":
            catalog = [item for item in catalog if item["name"] != "press_key"]
        elif fault == "changed width":
            obs["info"]["width"] += 4
        elif fault == "lost picture":
            obs["frames"] = obs["frames"][1:]
        elif fault == "corrupted JPEG":
            obs["frames"][0] = (obs["frames"][0][0], b"broken")
        else:
            raise ValueError(fault)
        return obs, catalog

    checks = {}
    for fault in ("missing receipt", "refused opening", "late delivery", "new key", "wrong clock",
                  "different controls", "new objective", "missing tool", "changed width", "lost picture",
                  "corrupted JPEG"):
        player = Agent()
        frame = 8 if fault in ("missing receipt", "refused opening", "late delivery") else 88
        for record in history[:26]:
            tick = record[0]["frame"]
            item = damaged(record, fault) if tick == frame else record
            assert decision(player, item) == (100 if tick == 4 else 0), (fault, tick)
        checks[fault] = frame
    return checks


def following_question(history, changed):
    """Construct the neutral period and the receipts after our first different move."""
    from agent import Agent

    player = Agent()
    original(player, history)
    held, neutral = history[1][0]["program"]
    held = dict(held, start_frame=96, end_frame=98)
    neutral = dict(neutral, start_frame=98, end_frame=98 + history[0][0]["info"]["watchdog_frames"])
    if changed:
        layout = puzzles["board"](17, 0)
        amount = layout["answer"]
        boards = [puzzles["render"](layout, n) for n in range(amount + 1)]
    else:
        amount = 1
        boards = [history[i][0]["image"] for i in (2, 22)]
    requests = []
    for record in history[23:23 + 4 * (amount + 1)]:
        obs, catalog = deepcopy(record)
        frame = obs["frame"]
        obs["program"] = [neutral]
        if frame == 96:
            obs["last_action"]["tool"] = "press_key"
            obs["held"]["keys"] = ["Space"]
            obs["program"] = [held, neutral]
            obs["program_left_s"] = .1
        else:
            value = (frame - 100) // 16
            obs["frames"] = [(t, boards[value]) for t, _ in obs["frames"]]
            obs["image"] = boards[value]
        duration = decision(player, (obs, catalog))
        if duration:
            requests.append([frame, duration])
            break
    assert requests == ([[100 + 16 * amount, 100]] if changed else []), requests
    return dict(answer=amount, subsequent_requests=requests)


def test(args):
    identity = opening["installed"](args)
    from agent import Agent

    history, wires = puzzles["camera"](args, replay)
    player = Agent()
    presses = original(player, history)
    assert original(player, history) == presses
    image = history[22][0]["image"]
    assert image == history[23][0]["image"]
    return dict(player=identity["notebook"], ordered_requests=wires, original_through_frame=92,
                presses=presses, answer_image=sha256(image).hexdigest(), clock_restart=True,
                disruptions=faults(history), same_question=following_question(history, False),
                new_question=following_question(history, True))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(test(args), indent=2))
