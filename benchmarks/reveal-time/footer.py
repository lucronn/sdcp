"""Replay the first long camera through either candidate and vary the pictured footer."""
from argparse import ArgumentParser
from copy import deepcopy
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageChops


FIRST = "dd3be8fd4f7ef1c7e2f2870aabd9c9473ca2812f8eb5c4adc43593b8778162b1"
SECOND = "54c8672caa5419f038d5e2ef8ccc1e2b948b469c66ed79ab61b4be2705c8c08c"
WIRES = "0d3b8ed1832f194e09300e271dac3836059770c22dce14184fea2e67428430ec"
FOOTER = (0, 606, 459, 773)
SKIP = ("skip", {})


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def camera(folder, reader):
    from kaggle_evaluation.core.relay import Client

    assert digest(folder / "turns.jsonl") == "f7da4a3d39d6afb8d3038e5d7bba3db1e52e57c3734772c649a6c05c6910f307"
    packets, actions = {}, {}
    wires = sha256()
    turns = reader(folder, 274, partial(Client.serialize_request, None))
    for frame, (row, context, packet, tools, _) in zip(range(4, 1097, 4), turns, strict=True):
        assert row["frame"] == packet["frame"] == frame
        wires.update(bytes.fromhex(context["wire_sha256"]))
        if frame <= 44:
            packets[frame] = packet, tools
            actions[frame] = row["tool"], row["params"]
    assert wires.hexdigest() == WIRES
    return packets, actions


def rgb(data):
    with Image.open(BytesIO(data)) as image:
        assert image.size == (459, 773)
        return image.convert("RGB")


def encode(image, quality):
    out = BytesIO()
    image.save(out, "JPEG", quality=quality, subsampling=0)
    return out.getvalue()


def substitute(sample, replacements):
    packet, tools = deepcopy(sample)
    packet["image"] = replacements.get(packet["image"], packet["image"])
    packet["frames"] = [(t, replacements.get(jpg, jpg)) for t, jpg in packet["frames"]]
    return packet, tools


def exercise(packets, actions, step, revised):
    from agent import Agent

    player = Agent()
    for frame in range(4, 25, 4):
        assert step(player, packets[frame]) == actions[frame], frame
    assert actions[32] == ("click", {"x": 32, "y": 233}) and actions[40] == SKIP
    target = actions[44]
    assert target == ("click", {"x": 76, "y": 233})
    before, after = (packets[n][0]["image"] for n in (36, 40))
    assert [jpeg for _, jpeg in packets[40][0]["frames"]] == [before, after, after, after]
    assert packets[44][0]["image"] == after
    footer = rgb(before).crop(FOOTER).tobytes()
    assert footer == rgb(after).crop(FOOTER).tobytes()

    def branch(replacements, balance, expected, following=None):
        fork = deepcopy(player)
        for frame in (28, 32, 36):
            assert step(fork, substitute(packets[frame], replacements)) == actions[frame], frame
        field = fork.unfamiliar.minefield
        assert field.flag_total == 20 and field.flags == field.confirmed_flags == {1}
        assert field.help[0] == 2 and field.grid.ys[-1] == FOOTER[1]
        old = field.board
        reply = step(fork, substitute(packets[40], replacements))
        assert reply == expected, (reply, expected)
        assert old[10] == -1 and field.board[10] == 2
        assert old[:10] + old[11:] == field.board[:10] + field.board[11:]
        assert field.balance == balance and field.flags == {1} and field.help[0] == 2
        result = dict(balance=balance, frame40=reply[0])
        if following is not None:
            assert reply == SKIP
            assert step(fork, substitute(packets[44], replacements)) == following
            result["frame44"] = following[0]
        return result

    early = target if revised else SKIP
    follow = None if revised else target
    actual = branch({}, None, early, follow)
    # Re-encode both sides with identical settings so the footer comparison
    # isolates the edit. At quality 99 the original 19 remains unreadable.
    base = {jpeg: encode(rgb(jpeg), 99) for jpeg in (before, after)}
    assert rgb(base[before]).crop(FOOTER).tobytes() == rgb(base[after]).crop(FOOTER).tobytes()
    controls = dict(unreadable=branch(base, None, early, follow),
                    readable=branch({j: encode(rgb(j), 100) for j in (before, after)}, 19, target))
    cases = {}
    for label, box in (("footer_edge", (448, 760, 456, 768)), ("count", (296, 624, 328, 648)),
                       ("contradictory_count", (288, 616, 344, 664))):
        image = rgb(after)
        if label == "contradictory_count":
            image.paste(rgb(packets[4][0]["image"]).crop(box), box)
            balance, later = 20, SKIP
        else:
            image.paste((160, 160, 160), box)
            balance, later = None, target
        changed = encode(image, 99)
        diff = ImageChops.difference(rgb(base[after]), rgb(changed)).getbbox()
        assert diff and box[0] <= diff[0] and box[1] <= diff[1]
        assert diff[2] <= box[2] and diff[3] <= box[3], (label, diff)
        result = branch({before: base[before], after: changed}, balance, SKIP, later)
        cases[label] = dict(changed_box=diff, **result)
    return dict(matching_prefix=9, request=32, recorded=44, trial=40 if revised else 44,
                target=target[1], observations=[38, 39, 40], square=10, clue=2, opening_total=20,
                flags=[1], footer=FOOTER, footer_rgb_sha256=sha256(footer).hexdigest(),
                actual=actual, controls=controls, mutations=cases)


def check(trial, benchmarks, lab):
    book, stage = trial / "sdcp-contest.ipynb", trial / "modules"
    notebook = digest(book)
    assert notebook in (FIRST, SECOND)
    kit = lab / "first/kits/wide"
    assert digest(kit / "gga/protocol.py") == "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6"
    previous = benchmarks / "board-starts/local-replay.json"
    assert digest(previous) == "7d946eb564ac730f989956ac0eadfde5258927ebd719d6ad00cfcb91c931ec81"
    for name, pin in json.loads(previous.read_bytes())["readers"].items():
        assert digest(benchmarks / name) == pin, name
    cells = run_path(str(benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"))
    reader = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))
    audit = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = {}
    for name, body in cells["python_cells"](json.loads(book.read_bytes())):
        assert name not in modules and (stage / name).read_bytes() == body, name
        modules[name] = sha256(body).hexdigest()
    assert len(modules) == 34
    step = run_path(str(Path(__file__).with_name("proof.py")))["step"]
    sys.path[:0] = [str(stage), str(kit)]
    packets, actions = camera(lab / "first/pairs/long-parent", reader["camera_turns"])
    result = exercise(packets, actions, step, notebook == SECOND)
    loaded = audit["loaded_files"](stage, modules, kit)
    assert {"agent.py", "minefield.py", "action_receipt.py"} <= loaded.keys()
    return dict(notebook=notebook, minefield=modules["minefield.py"], requests=274,
                ordered_requests=WIRES, **result, passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("trial", "benchmarks", "lab", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    report = check(args.trial.resolve(), args.benchmarks.resolve(), args.lab.resolve())
    with args.output.open("x") as stream:
        print(json.dumps(report, indent=2), file=stream)
    print("Click at", report["trial"], "for", report["target"], "with all footer controls verified")
