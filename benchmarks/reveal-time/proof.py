"""Replay the first isolated reveal from the issue 371 camera and perturb its evidence."""
from argparse import ArgumentParser
from copy import deepcopy
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def recording(camera, evidence, reader):
    from kaggle_evaluation.core.relay import Client

    for name, pin in evidence["evidence"].items():
        assert digest(camera / name) == pin, name
    requests = sha256()
    packets, actions = {}, {}
    turns = reader(camera, 99, partial(Client.serialize_request, None))
    for frame, (row, context, packet, tools, _) in zip(range(4, 397, 4), turns, strict=True):
        assert row["frame"] == packet["frame"] == frame
        assert [t for t, _ in packet["frames"]] == [i / 20 for i in range(frame - 3, frame + 1)]
        assert packet["image"] == packet["frames"][-1][1]
        requests.update(bytes.fromhex(context["wire_sha256"]))
        if frame <= 48:
            packets[frame] = packet, tools
            actions[frame] = row["tool"], row["params"]
    assert requests.hexdigest() == evidence["ordered_requests"]
    return packets, actions


def step(player, sample):
    from gga.protocol import Observation, ToolSpec, validate

    packet, tools = deepcopy(sample)
    obs = Observation(**packet)
    reply = player.step(obs, [ToolSpec(**tool) for tool in tools])
    return reply.tool, validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])


def repeat(packet, picture):
    packet["image"] = picture
    packet["frames"] = [(t, picture if i else jpeg) for i, (t, jpeg) in enumerate(packet["frames"])]


def swap_clue(jpeg, source, destination):
    # Measured on this 900 x 760 recording. Keep each tile's border intact.
    def interior(index):
        row, col = divmod(index, 10)
        x, y = 210 + 48 * col, 140 + 48 * row
        return x + 5, y + 5, x + 43, y + 43

    with Image.open(BytesIO(jpeg)) as image:
        image.paste(image.crop(interior(source)), interior(destination))
        out = BytesIO()
        image.save(out, "JPEG", quality=100, subsampling=0)
    return out.getvalue()


def exercise(packets, actions):
    from agent import Agent

    skip = ("skip", {})
    target = actions[40]
    assert actions[24] == actions[32] == actions[36] == skip
    assert actions[28] == ("click", {"x": 570, "y": 308})
    assert target == ("click", {"x": 618, "y": 308})
    player = Agent()
    snapshots = {}
    for frame in range(4, 33, 4):
        assert step(player, packets[frame]) == actions[frame], frame
        if frame in (20, 28, 32):
            snapshots[frame] = deepcopy(player)
    old = packets[32][0]["image"]
    current = packets[36][0]["image"]
    assert old != current == packets[40][0]["image"]
    assert [jpg for _, jpg in packets[36][0]["frames"]] == [old, current, current, current]
    assert step(player, packets[36]) == target
    before = snapshots[32].unfamiliar.minefield.board
    after = player.unfamiliar.minefield.board
    assert before[37] == -1 and after[37] == 3
    assert before[:37] + before[38:] == after[:37] + after[38:]

    negatives, fallbacks = {}, {}

    def reject(name, frame, change, fallback=False):
        # Branch from an unmodified prefix. Only continue if the real next
        # receipt still corresponds to the control emitted on this branch.
        fork = deepcopy(snapshots[frame - 4])
        packet, tools = deepcopy(packets[frame])
        change(packet)
        assert step(fork, (packet, tools)) == skip, name
        if frame == 32:
            assert step(fork, packets[36]) == skip, name
        negatives[name] = dict(changed=frame, skipped=24 if frame == 24 else 36)
        if fallback:
            assert step(fork, packets[40]) == target, name
            fallbacks[name] = 40
        return fork.unfamiliar.minefield.board

    reject("repeated_opening", 24, lambda p: repeat(p, p["image"]))
    replaced = {"tool": "click", "released": {"keys": [], "buttons": ["left"]}}
    dropped = [{"tool": "click", "code": "input_failed", "reason": "an input failed"}]
    for frame, tool in ((32, "click"), (36, "skip")):
        reject(tool + "_missing", frame, lambda p: p.update(last_action={}))
        for label, fields in (
            ("wrong_tool", {"tool": "press_key"}), ("failed", {"ok": False}),
            ("stale", {"frame": frame - 4}), ("reused", {"run_frame": frame - 4}),
            ("late", {"received_frame": frame + 1}), ("notice", {"notice": "late"}),
            ("replaced", {"replaced": replaced}), ("dropped", {"dropped": dropped}),
            ("refused", {"refused": True}),
        ):
            reject(tool + "_" + label, frame, lambda p: p["last_action"].update(fields))
        reject(tool + "_short_camera", frame, lambda p: p.update(frames=p["frames"][1:]), True)
        reject(tool + "_stale_time", frame,
               lambda p: p.update(frames=[p["frames"][1], *p["frames"][1:]]), True)

    reject("missed_press", 32, lambda p: p["held"].update(buttons=[]), True)
    reject("wrong_pointer", 32, lambda p: p["held"].update(pointer=[618, 308]), True)
    reject("held_button", 36, lambda p: p["held"].update(buttons=["left"]), True)
    reject("held_key", 36, lambda p: p["held"].update(keys=["Enter"]), True)
    reject("pending_program", 36, lambda p: p.update(program_left_s=0.05), True)
    reject("active_program", 36, lambda p: p["program"][0].update(buttons=["left"]), True)
    reject("two_equal", 36, lambda p: p.update(frames=[p["frames"][0], (1.7, old), *p["frames"][2:]]), True)
    reject("wrong_latest", 36, lambda p: p.update(frames=[*p["frames"][:-1], (1.8, old)]), True)
    reject("missing_picture", 36, lambda p: p.update(frames=[(1.65, b""), *p["frames"][1:]]), True)
    reject("still_covered", 36, lambda p: repeat(p, old))
    spread = reject("multiple_reveals", 36, lambda p: repeat(p, packets[48][0]["image"]))
    assert spread[37] == 3 and spread[38] > 0
    changed = reject("changed_clue", 36, lambda p: repeat(p, swap_clue(current, 37, 18)))
    assert before[18] == 1 and changed[18] == changed[37] == 3
    zero = reject("zero_reveal", 36, lambda p: repeat(p, swap_clue(current, 0, 37)))
    assert zero[37] == 0
    assert step(deepcopy(snapshots[32]), packets[40]) == skip
    negatives["missed_observation"] = dict(omitted=36, skipped=40)

    # Isolate in-progress solver operations from the independent packet tests.
    operations = {}
    for field, value in (("mark_board", before), ("spent_from", 3), ("reconciling", True)):
        fork = deepcopy(snapshots[32])
        setattr(fork.unfamiliar.minefield, field, value)
        assert step(fork, packets[36]) == skip, field
        operations[field] = "skip"
    return dict(matching_prefix=8, opening=dict(frame=24, action="skip"),
                earlier=dict(request=28, recorded=40, trial=36, target=target[1],
                             observations=[34, 35, 36], clue=after[37]),
                negative_checks=negatives, fallback_checks=fallbacks, operation_checks=operations)


def check(trial, benchmarks, reference):
    previous = benchmarks / "board-starts/local-replay.json"
    assert digest(previous) == "7d946eb564ac730f989956ac0eadfde5258927ebd719d6ad00cfcb91c931ec81"
    parent = json.loads(previous.read_bytes())
    for name, pin in parent["readers"].items():
        assert digest(benchmarks / name) == pin, name
    cells = run_path(str(benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"))
    reader = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))
    audit = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    book = trial / "sdcp-contest.ipynb"
    stage, kit = trial / "modules", reference / "kits/walk"
    assert digest(kit / "gga/protocol.py") == "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6"
    modules = {}
    for name, body in cells["python_cells"](json.loads(book.read_bytes())):
        assert name not in modules and (stage / name).read_bytes() == body, name
        modules[name] = sha256(body).hexdigest()
    assert modules.keys() == parent["modules"].keys()
    assert {k for k in modules if modules[k] != parent["modules"][k]} == {"minefield.py"}
    sys.path[:0] = [str(stage), str(kit)]
    evidence = parent["games"]["field"]
    packets, actions = recording(reference / "pairs/field-trial", evidence, reader["camera_turns"])
    result = exercise(packets, actions)
    loaded = audit["loaded_files"](stage, modules, kit)
    assert {"agent.py", "minefield.py", "action_receipt.py"} <= loaded.keys()
    return dict(notebook=digest(book), parent=parent["notebook"], modules=modules, loaded=sorted(loaded),
                recording=dict(requests=99, ordered_requests=evidence["ordered_requests"],
                               evidence=evidence["evidence"]), **result, passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("trial", "benchmarks", "reference", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    result = check(args.trial.resolve(), args.benchmarks.resolve(), args.reference.resolve())
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
    print("Matched frame 40 at 36,", len(result["negative_checks"]), "negative packets,",
          len(result["fallback_checks"]), "normal confirmations,", len(result["operation_checks"]), "operation guards")
