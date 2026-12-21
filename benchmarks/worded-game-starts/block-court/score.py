"""Reconcile each pictured piece with the preceding board and an acknowledged arrow."""

import argparse
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from results import Episode, read

CASES = {
    "A-start-only": (HERE.parent / "blocks-trial", "start_only", "A"),
    "A-trial": (HERE / "A-trial", "trial", "A"),
    "B-start-only": (HERE / "B-start-only", "start_only", "B"),
    "B-trial": (HERE / "B-trial", "trial", "B"),
}


def rows_after_drop(pile, shape, dy):
    at_rest = {(x, y + dy) for x, y in shape}
    if pile & at_rest or any(y >= 20 for x, y in at_rest):
        return None, []
    if not any(y == 19 or (x, y + 1) in pile for x, y in at_rest):
        return None, []
    before = pile | at_rest
    full = [y for y in range(20) if sum(r == y for _, r in before) == 10]
    after = {(x, y + sum(k > y for k in full)) for x, y in before if y not in full}
    return after, full


def read_game(folder, identity, layout):
    episode = Episode(folder, identity)
    camera = read(HERE / "cameras.json")[layout]
    return read_positions(episode, camera)


def read_positions(episode, camera):
    first = episode.packets[0]["info"]
    assert [first["width"], first["height"]] == camera["viewport"]
    assert episode.practice["practice_date"] == camera["day"]
    assert not {"title", "game_id", "genre"} & first.keys()
    if "seed_salt" in camera:
        assert episode.practice["practice_seed_salt"] == camera["seed_salt"]
    t0 = episode.frames[0][1]
    # The two court rectangles were measured in empty opening pictures.
    # Their ten by twenty cell centers are independent of contestant calibration.
    left, top, pitch = camera["first_center_and_pitch"]
    xs, ys = left + pitch * np.arange(10), top + pitch * np.arange(20)

    def samples(key):
        with Image.open(BytesIO(episode.images[key])) as image:
            assert image.size == tuple(camera["viewport"])
            return np.asarray(image.convert("RGB"), dtype=np.int16)[ys[:, None], xs]

    empty = samples(t0)

    @lru_cache(maxsize=None)
    def cells(key):
        ys, xs = np.where(np.abs(samples(key) - empty).max(axis=2) >= 80)
        return frozenset(zip(xs.tolist(), ys.tolist()))

    arrows = {}
    for command, next_row in zip(episode.rows, episode.rows[1:]):
        ack = next_row["previous"]
        if command["tool"] == "press_key" and command["params"]["key"] in (
            "ArrowLeft",
            "ArrowRight",
        ):
            assert ack["ok"] and ack["frame"] == next_row["frame"]
            arrows[ack["frame"]] = command["params"]["key"]
    old = pile = frozenset()
    previous_key = None
    previous_frame = -2
    shifts, locks, uncertain = [], [], []
    used = set()
    for tick, key in sorted(episode.by_frame.items()):
        board = cells(key)
        upper = {(x, y) for x, y in board if y < 4}
        orphan = board - upper
        entering = (
            len(upper) == 4
            and min(y for _, y in upper) <= 2
            and (not orphan or min(y for _, y in orphan) > max(y for _, y in upper) + 1)
        )
        before = old - pile
        consecutive = tick == previous_frame + 1
        if entering and orphan != pile:
            confirmed = False
            if consecutive and len(before) == 4:
                for down in (0, 1):
                    after, full = rows_after_drop(pile, before, down)
                    if after == orphan:
                        locks.append(
                            dict(
                                frame=tick,
                                seconds=tick / 20,
                                lines=len(full),
                                before=previous_key,
                                after=key,
                            )
                        )
                        confirmed = True
                        break
            if not confirmed:
                uncertain.append(tick)
            pile = orphan
        else:
            piece = board - pile
            if consecutive and len(before) == len(piece) == 4 and old != board:
                # Attribute one visual shift to one acknowledged arrow. The
                # next arrow takes precedence as soon as it enters the game.
                issued = next(
                    (f for f in range(tick, tick - 4, -1) if f in arrows), None
                )
                if issued is not None and issued not in used:
                    dx = 1 if arrows[issued] == "ArrowRight" else -1
                    if any(
                        {(x + dx, y + dy) for x, y in before} == piece for dy in (0, 1)
                    ):
                        shifts.append(
                            dict(
                                ack_frame=issued,
                                key=arrows[issued],
                                frame=tick,
                                seconds=tick / 20,
                                before=previous_key,
                                after=key,
                            )
                        )
                        used.add(issued)
        old, previous_key, previous_frame = board, key, tick
    return dict(
        seed=episode.practice["seed"],
        viewport=camera["viewport"],
        decisions=len(episode.rows),
        missing=episode.missing,
        steering=len(shifts),
        placements=len(locks),
        cleared_rows=sum(event["lines"] for event in locks),
        unscored_spawns=uncertain,
        shifts=shifts,
        locks=locks,
    )


def report():
    ids = read(HERE / "identity.json")
    result = {
        name: read_game(path, ids[role], layout)
        for name, (path, role, layout) in CASES.items()
    }
    recovery = read(HERE / "next-piece/identity.json")["trial"]
    for a in "AB":
        result[a + "-recovery"] = read_game(
            HERE / "next-piece" / (a + "-trial"), recovery, a
        )
        assert result[a + "-recovery"]["seed"] == result[a + "-start-only"]["seed"]
    for a in "AB":
        assert result[a + "-start-only"]["seed"] == result[a + "-trial"]["seed"]
    pitch = read(HERE / "square-pitch/identity.json")["trial"]
    result["C-start-only"] = read_game(HERE / "C-start-only", ids["start_only"], "C")
    for a in "ABC":
        result[a + "-pitch"] = read_game(
            HERE / "square-pitch" / (a + "-trial"), pitch, a
        )
        assert result[a + "-start-only"]["seed"] == result[a + "-pitch"]["seed"]
    assert len({result[a + "-pitch"]["seed"] for a in "ABC"}) == 3
    fit = read(HERE / "picture-fit/identity.json")["trial"]
    result["D-start-only"] = read_game(HERE / "D-start-only", ids["start_only"], "D")
    for a in "ABCD":
        result[a + "-fit"] = read_game(HERE / "picture-fit" / (a + "-trial"), fit, a)
        assert result[a + "-start-only"]["seed"] == result[a + "-fit"]["seed"]
    assert len({result[a + "-fit"]["seed"] for a in "ABCD"}) == 4
    return result


def qualification(result):
    verdicts = {}
    for role, layouts in (
        ("trial", "AB"),
        ("recovery", "AB"),
        ("pitch", "ABC"),
        ("fit", "ABCD"),
    ):
        trials = {case: result[case + "-" + role] for case in layouts}
        failures = {}
        for case, row in trials.items():
            why = []
            if row["missing"]:
                why.append("missed decision")
            if not row["steering"]:
                why.append("no confirmed sideways movement")
            if row["placements"] < 3:
                why.append("fewer than three confirmed placements")
            if why:
                failures[case] = why
        cleared = sum(row["cleared_rows"] for row in trials.values())
        verdicts[role] = dict(
            qualifies=not failures and cleared > 0,
            failed_boards=failures,
            total_rows_cleared=cleared,
        )
    return verdicts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = report()
    if args.check:
        assert result == read(HERE / "outcomes.json")
        assert qualification(result) == read(HERE / "selection.json")["live_criteria"]
    print(json.dumps(result, indent=2))
