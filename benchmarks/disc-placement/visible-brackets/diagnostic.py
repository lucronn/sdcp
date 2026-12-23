"""Repeat only the narrow run's recorded clicks on a wide camera and verify the shared positions."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit import HERE, brackets, notation, photographed_board, read


def make(source, recorded, output):
    sys.path.insert(0, str(source))
    from build_submission import build_notebook

    score = read(HERE / "narrow-trial.json")
    assert (
        read(recorded / "practice.json")["notebook_sha256"]
        == read(HERE / "builds.json")["trial"]["notebook"]
    )
    rows = [json.loads(line) for line in (recorded / "turns.jsonl").read_bytes().splitlines()]
    raw_clicks = [r for r in rows if r["tool"] == "click"]
    x, y, pitch = read(HERE / "judge-grids.json")["wide"]
    steps = {}
    for event, confirmed in zip(raw_clicks, score["clicks"], strict=True):
        assert (
            event["frame"] == confirmed["frame"]
            and confirmed["lines"]
            and confirmed["confirmed_frame"]
        )
        index = confirmed["cell"]
        steps[event["frame"]] = (
            round(x + (ord(index[0]) - ord("a") + 0.5) * pitch),
            round(y + (int(index[1]) - 0.5) * pitch),
        )
    body = (
        "from gga.protocol import Action\n\nRECORDED = " + repr(steps) + "\n\n"
        "class Agent:\n"
        "    def step(self, obs, tools):\n"
        "        point = RECORDED.get(obs.frame)\n"
        "        if point is None:\n"
        "            return Action('skip', {})\n"
        "        return Action('click', {'x': point[0], 'y': point[1]})\n"
    )
    output.write_text(json.dumps(build_notebook(body), indent=1) + "\n")


def states(folder, view):
    rect = read(HERE / "judge-grids.json")[view]
    frames = {}
    for pkt in read(folder / "pictures.json"):
        for seconds, key in pkt["recent"]:
            number = round(seconds * 20)
            if number in frames:
                assert frames[number] == key
            frames[number] = key
    cache = {}
    boards = []
    for frame, key in sorted(frames.items()):
        if key not in cache:
            raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            cache[key] = photographed_board(raw, rect)
        boards.append((frame, cache[key], key))
    return boards


def distinct(rows, mask):
    boards = []
    for n, board, key in rows:
        cropped = "".join(s if i in mask else "?" for i, s in enumerate(board))
        if not boards or cropped != boards[-1]:
            boards.append(cropped)
    return boards


def inspect(narrow, wide, book):
    original = read(narrow / "practice.json")
    diagnostic = read(wide / "practice.json")
    assert (
        original["seed"] == diagnostic["seed"]
        and diagnostic["notebook_sha256"] == sha256(book.read_bytes()).hexdigest()
    )
    turns = [json.loads(line) for line in (wide / "turns.jsonl").read_bytes().splitlines()]
    narrow_clicks = [r["frame"] for r in read(HERE / "narrow-trial.json")["clicks"]]
    clicks = [e["frame"] for e in turns if e["tool"] == "click"]
    assert narrow_clicks == clicks
    first, second = states(narrow, "development"), states(wide, "wide")
    mask = {i for i, s in enumerate(first[0][1]) if s != "?"}
    assert all({i for i, s in enumerate(b) if s != "?"} == mask for _, b, _ in first)
    a, b = distinct(first, mask), distinct(second, mask)
    matched = a == b
    end, key = second[-1][1:]
    positions = {}
    if matched:
        assert "?" not in end
        for i in range(64):
            lines = brackets(end, i)
            if lines:
                positions[notation(i)] = dict(
                    target_visible=i in mask,
                    lines=[[notation(j) for j in line] for line in lines],
                    missing=[[notation(j) for j in line if j not in mask] for line in lines],
                )
    return dict(
        seed=original["seed"],
        notebook=diagnostic["notebook_sha256"],
        scheduled=299,
        steps=diagnostic["steps"],
        refused=diagnostic["refused"],
        dropped=diagnostic["dropped"],
        errors=diagnostic["agent_errors"],
        scripted_clicks=len(clicks),
        source_states=len(a),
        projected_states=len(b),
        all_positions_agree=matched,
        full_last_image=key,
        full_last_position=end if matched else None,
        black_legal_at_stop=positions,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command", required=True)
    make_cmd = cmds.add_parser("make")
    check = cmds.add_parser("check")
    for command, args in (
        (make_cmd, ("source", "recorded", "output")),
        (check, ("narrow", "wide", "book", "output")),
    ):
        for arg in args:
            command.add_argument(arg, type=Path)
    a = cli.parse_args()
    if a.command == "make":
        make(a.source.resolve(), a.recorded, a.output)
    else:
        result = inspect(a.narrow, a.wide, a.book)
        a.output.write_text(json.dumps(result, indent=2) + "\n")
        print(result)
