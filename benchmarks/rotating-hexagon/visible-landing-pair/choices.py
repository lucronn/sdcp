"""Explain a shared camera at the first changed live turn and count eligible prior pictures."""

from argparse import ArgumentParser
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_bytes())


def inspect_source(players):
    sys.path[:0] = [str(players / "trial"), str(players / "kit")]
    import agent
    import hexagon

    pin = read(HERE / "builds.json")["trial"]
    assert sha256(Path(hexagon.__file__).read_bytes()).hexdigest() == pin["hexagon"]
    assert sha256((players / "trial.ipynb").read_bytes()).hexdigest() == pin["notebook"]
    return agent, hexagon


def marker_pixels(img, center, state, hexagon):
    cx, cy, radius = center
    tolerance = max(2, state["thickness"] * 0.4)
    expected = {lane: (gap, tone) for gap, lane, tone in state["incoming"]}
    markers = []
    for lane, tone in state["close"]:
        dx, dy = hexagon.DIRECTIONS[lane]
        distance = round(radius) - 1
        coords = []
        while True:
            xy = round(cx + distance * dx), round(cy + distance * dy)
            if not (1 <= xy[0] < img.width - 1 and 1 <= xy[1] < img.height - 1):
                break
            coords.append(xy)
            distance += 1
        edge = round(radius)
        for value, chunk in groupby(
            enumerate(coords), key=lambda item: hexagon.color(img.getpixel(item[1]))
        ):
            segment = list(chunk)
            if value is None or len(segment) < tolerance:
                continue
            first = round(radius) - 1 + segment[0][0]
            gap = first - edge
            if gap > tolerance:
                assert (gap, value) == expected[lane] and tone == value
                markers.append(segment[len(segment) // 2][1])
                break
            edge = first + len(segment)
    assert len(markers) == len(state["close"])
    return dict(size=img.size, pixels=markers)


def pictured(race, key, agent, hexagon, *, mark=False):
    raw = (race / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(raw).hexdigest() == key
    img = agent.game_thumbnail(raw, 256)
    board = hexagon.scan_board(img, agent.component_boxes)
    if board is None or not board[1]:
        return None
    stacks, inc, thickness = board
    nearest, side, color = inc[0]
    old = hexagon.steering(stacks, side, color)
    new = hexagon.group_steering(stacks, inc, thickness)
    close = [(lane, tone) for gap, lane, tone in inc if gap <= nearest + thickness]
    state = dict(
        stacks=stacks,
        incoming=inc,
        close=close,
        thickness=thickness,
        release=dict(steps=old, projected=hexagon.group_clearance(stacks, close, old)),
        trial=dict(steps=new, projected=hexagon.group_clearance(stacks, close, new)),
    )
    if mark:
        state["markers"] = marker_pixels(
            img, hexagon.core(img, agent.component_boxes), state, hexagon
        )
    return state


def count(root, players):
    agent, hexagon = inspect_source(players)
    source = read(HERE.parent / "turns/builds.json")["trial"]
    result = {}
    for name in ("august", "october"):
        race = root / name / "evidence/first/steering"
        receipt = read(race / "practice.json")
        assert (
            receipt["notebook_sha256"] == source["notebook"]
            and receipt["source_sha256"] == source["agent"]
        )
        turns = [
            json.loads(l) for l in (race / "turns.jsonl").read_bytes().splitlines()
        ]
        assert [r["frame"] for r in turns] == list(range(4, 2400, 4))
        multi = close = different = 0
        for turn in turns:
            state = pictured(race, turn["image_sha256"], agent, hexagon)
            if state:
                multi += len(state["incoming"]) >= 2
                close += len(state["close"]) >= 2
                different += state["trial"]["steps"] != state["release"]["steps"]
        result[name] = dict(
            pictures=len(turns),
            multiple=multi,
            within_one_thickness=close,
            different_destination=different,
        )
    return result


def action(steps):
    return (
        ["press_key", {"key": "ArrowRight" if steps > 0 else "ArrowLeft"}]
        if steps
        else ["skip", {}]
    )


def first_choices(root, players):
    agent, hexagon = inspect_source(players)
    data = read(HERE / "results.json")["courses"]
    result = {}
    for name, measurement in data.items():
        attempt = measurement["used"]
        row = measurement["attempts"][attempt]
        first = row["controls"]["first_difference"]
        turns = row["first_changed_turn"]
        if first is None or turns["release"]["image"] != turns["trial"]["image"]:
            result[name] = None
            continue
        key = turns["trial"]["image"]
        state = pictured(
            root / name / "evidence" / attempt / "trial", key, agent, hexagon, mark=True
        )
        assert state and all(
            action(state[r]["steps"]) == turns[r]["reply"] for r in ("release", "trial")
        )
        assert state["trial"]["projected"] > state["release"]["projected"]
        result[name] = dict(frame=first, picture=key, **state)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prior", "fresh"))
    parser.add_argument("root", type=Path)
    parser.add_argument("players", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    f = count if args.mode == "prior" else first_choices
    report = f(args.root.resolve(), args.players.resolve())
    encoded = json.dumps(report, indent=2) + "\n"
    path = HERE / (
        "prior-pictures.json" if args.mode == "prior" else "first-choices.json"
    )
    if args.check:
        assert json.loads(encoded) == read(path)
    else:
        path.write_text(encoded)
    print(json.dumps({k: v.get("frame", v) if v else None for k, v in report.items()}))
