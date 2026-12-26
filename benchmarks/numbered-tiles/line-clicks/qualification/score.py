"""Check each numbered transition against the preceding physical game input and its receipt."""

import itertools
import json
import sys
from argparse import ArgumentParser
from collections import Counter
from functools import cache
from hashlib import sha256
from pathlib import Path
from runpy import run_path

import pyarrow.parquet as pq
from circuit import FIXTURE, LINE, PINS, ROOMS, TILES, read, write
from PIL import Image, ImageChops

ARROWS = run_path(str(TILES / "arrow-direction/measure.py"))
LINE_READER = run_path(str(LINE / "measure.py"))


def destination(board, side, mode, turn, y0):
    if mode in ("tile", "gap"):
        if turn["tool"] != "press_key":
            raise ValueError("Unexpected input for keyboard controls")
        dy, dx = ARROWS["DIRECTIONS"][turn["params"]["key"]]
        sense = 1 if mode == "gap" else -1
        row, col = divmod(board.index(0), side)
        row, col = row + sense * dy, col + sense * dx
        if not (0 <= row < side and 0 <= col < side):
            return None
        return row * side + col
    if turn["tool"] != "click":
        raise ValueError("Unexpected input for pointer controls")
    x, y = turn["params"]["x"], turn["params"]["y"]
    x0 = 420 - 24 * (side - 1)
    col, row = round((x - x0) / 48), round((y - y0) / 48)
    if not (
        0 <= col < side
        and 0 <= row < side
        and abs(x - x0 - 48 * col) < 22
        and abs(y - y0 - 48 * row) < 22
    ):
        raise ValueError("Click missed the measured tile")
    return row * side + col


def episode(folder, room, glyphs, decode):
    side, seed, mode, brief = ROOMS[room]
    camera = read(folder / "pictures.json")
    turns = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    first_info = camera[0]["info"]
    assert (
        first_info["controls"] == brief and first_info["description"] == FIXTURE["GOAL"]
    )
    assert [first_info[k] for k in ("width", "height", "fps", "grid_frames")] == [
        840,
        700,
        20,
        4,
    ]
    assert not any(
        {"game_id", "title", "genre"} & (v["info"] or {}).keys() for v in camera
    )

    @cache
    def pictured(digest):
        blob = (folder / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(blob).hexdigest() == digest
        board = decode(blob, side, 840, glyphs)
        return board if sorted(board) == list(range(side**2)) else None

    seen, actions, photos, moves, faults = {}, {}, {}, [], []
    goal = [*range(1, side**2), 0]
    first = state = won = pending = None
    receipts = {a["frame"]: b["previous"] for a, b in itertools.pairwise(turns)}
    for v, t in zip(camera, turns, strict=True):
        frame, clock, tool = t["frame"], t["seconds"], t["tool"]
        assert (v["frame"], v["seconds"], v["image"]) == (
            frame,
            clock,
            t["image_sha256"],
        )
        assert frame not in actions
        board = seen[frame] = pictured(v["image"])
        actions[frame], photos[frame] = (tool, t["params"]), v["image"]
        if board is not None:
            if first is None:
                first = state = board
            elif state != board:
                if pending is None or pending["expected"] != board:
                    faults.append([frame, "unexplained numbered transition"])
                else:
                    ack = receipts.get(pending["input_frame"], {})
                    if (
                        ack.get("tool") != pending["tool"]
                        or not ack.get("ok")
                        or not pending["input_frame"]
                        <= ack.get("run_frame", -1)
                        <= frame
                    ):
                        faults.append([frame, "missing accepted input"])
                    moves.append(
                        {
                            "frame": frame,
                            "seconds": clock,
                            "before": state,
                            "after": board,
                            "input_frame": pending["input_frame"],
                            "tool": pending["tool"],
                            "key": pending["key"],
                            "tiles": pending["tiles"],
                            "run_frame": ack.get("run_frame"),
                        }
                    )
                pending, state = None, board
            if board == goal and won is None:
                won = clock
        if tool == "skip":
            continue
        if board is None or won is not None or pending is not None:
            faults.append([frame, "input before a settled board or after finish"])
            continue
        try:
            end = destination(board, side, mode, t, glyphs[0])
            if end is None:
                continue  # Native wall press can leave the board unchanged.
            change = LINE_READER["expected_line"](board, end, side)
            if change is None or (room == "room-d" and change[1] != 1):
                raise ValueError("Move outside documented game control")
            following, length = change
            pending = {
                "expected": following,
                "tiles": length,
                "input_frame": frame,
                "key": t["params"].get("key"),
                "tool": tool,
            }
        except (KeyError, ValueError) as exc:
            faults.append([frame, str(exc)])
    assert first is not None and first != goal
    report = {
        "side": side,
        "seed": seed,
        "opening": first,
        "final": state,
        "won_s": won,
        "turns": len(turns),
        "missing": sorted(set(range(4, 600, 4)) - actions.keys()),
        "actions": dict(Counter(a[0] for a in actions.values())),
        "confirmed": len(moves),
        "multi": sum(m["tiles"] > 1 for m in moves),
        "unreadable": sum(v is None for v in seen.values()),
        "faults": faults,
    }
    recent = {}
    for packet in camera:
        for t, digest in packet["recent"]:
            frame = round(t * 20)
            assert recent.setdefault(frame, digest) == digest
    return (
        report,
        moves,
        {
            "actions": actions,
            "boards": seen,
            "pictures": photos,
            "camera_frames": recent,
        },
    )


def changed_pixels(root, plain, frames):
    """Count displayed RGB pixels that changed in pictures with different JPEG hashes."""
    result = []
    for frame in frames:
        images = []
        for role in ("selected", "trial"):
            key = plain[role]["camera_frames"].get(frame)
            if key is None:
                continue
            path = root / role / "games/room-d/pictures" / (key + ".jpg")
            assert sha256(path.read_bytes()).hexdigest() == key
            with Image.open(path) as image:
                images.append(image.convert("RGB"))
        if len(images) != 2:
            result.append({"frame": frame, "missing_picture": True})
            continue
        difference = ImageChops.difference(*images)
        r, g, b = difference.split()
        maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
        result.append(
            {
                "frame": frame,
                "pixels": sum(maximum.histogram()[1:]),
                "bounds": list(maximum.getbbox() or ()),
            }
        )
    return result


def measure(root, refs, sdk, source, output):
    sys.path[:0] = [str(sdk), str(source)]
    reader = run_path(
        str(TILES / "portable-digits/browser-regular/original_fixture.py")
    )
    glyphs = {s: ARROWS["template"](refs, s, reader) for s in (3, 4)}
    registry = read(root / "kit/games.json")["games"]
    assert list(registry) == list(ROOMS)
    hashes = read(root / "kit/fixture-hashes.json")
    for name, (side, seed, mode, brief) in ROOMS.items():
        game = registry[name]
        assert not game["published"] and game["controls"] == brief
        entry = root / "kit/assets" / game["entry"]
        for ext in ("js", "wasm"):
            assert (
                sha256(entry.with_suffix("." + ext).read_bytes()).hexdigest()
                == FIXTURE["ASSETS"][ext]
            )
        html = entry.read_bytes()
        assert sha256(html).hexdigest() == hashes[name]
        inserted = f'<script>history.replaceState(null, "", "#{side}x{side}%23{seed}");</script>\n'
        if mode in ("tile", "gap"):
            inserted += f'<script type="text/plain" class="preferences">arrow-semantics={mode}\n</script>\n'
        opening = b"<head>\n" + inserted.encode()
        assert html.count(opening) == 1
        assert (
            sha256(html.replace(opening, b"<head>")).hexdigest()
            == FIXTURE["ASSETS"]["html"]
        )
    output.mkdir(parents=True, exist_ok=True)
    players, plain = {}, {}
    for role, pin in PINS.items():
        base = root / role
        listener = read(base / "notebook/listening.json")
        assert listener["notebook_sha256"] == read(pin)["notebook"]
        sessions = read(base / "episode-camera.json")
        official = read(base / "gga_run_details.json")["per_game_results"]
        saved = pq.read_table(base / "submission.parquet").to_pylist()
        rows = {}
        for room, s, native, parquet in zip(
            ROOMS, sessions, official, saved, strict=True
        ):
            path = base / "games" / room
            status = read(path / "practice.json")
            assert (
                s["game"] == native["game_id"] == status["game"] == room
                and not s["published"]
            )
            assert s["listener"] == {
                k: listener[k] for k in ("pid", "port", "notebook_sha256")
            }
            assert (
                not s["first_action"]
                and s["first_frame"] == 4
                and parquet == status["gateway_row"]
            )
            assert status["notebook_sha256"] == listener["notebook_sha256"]
            assert (
                native["status"] == "ok"
                and status["game_s"] == native["elapsed_s"] == 30
            )
            row, moves, checks = episode(
                path, room, glyphs[ROOMS[room][0]], reader["decode"]
            )
            assert row["turns"] == s["checked"] == native["steps"] == status["steps"]
            row.update(
                organizer_seed=status["seed"],
                errors=status["agent_errors"] + native["action_errors"],
                dropped=status["dropped"],
                refused=status["refused"],
                first_move=moves[0] if moves else None,
            )
            rows[room] = row
            write(output / (role + "-" + room + ".json"), moves)
            if room == "room-d":
                plain[role] = checks
        players[role] = {
            "listener": {k: listener[k] for k in ("pid", "port", "notebook_sha256")},
            "games": rows,
        }
    checks = {}
    for k, left in plain["selected"].items():
        right = plain["trial"][k]
        frames = sorted(left.keys() | right.keys())
        diffs = [
            f for f in frames if f not in left or f not in right or left[f] != right[f]
        ]
        checks[k] = {
            "total": len(frames),
            "same": len(frames) - len(diffs),
            "different_frames": diffs,
        }
    checks["pixel_changes"] = changed_pixels(
        root, plain, checks["camera_frames"]["different_frames"]
    )
    old, trial = (players[k]["games"] for k in ("selected", "trial"))
    assert all(
        old[k]["opening"] == trial[k]["opening"]
        and old[k]["organizer_seed"] == trial[k]["organizer_seed"]
        for k in ROOMS
    )
    assert (
        trial["room-a"]["opening"]
        == trial["room-b"]["opening"]
        == trial["room-d"]["opening"]
    )
    complete = all(
        not (r["missing"] or r["errors"] or r["faults"] or r["dropped"] or r["refused"])
        and r["turns"] == 149
        for player in (old, trial)
        for r in player.values()
    )
    passed = (
        complete
        and all(r["won_s"] is not None for r in trial.values())
        and all(trial[k]["confirmed"] > 0 for k in ("room-a", "room-b"))
        and trial["room-c"]["actions"].get("click", 0) <= 50
        and trial["room-c"]["multi"] > 0
        and old["room-d"]["won_s"] is not None
        and checks["actions"]["same"] == checks["boards"]["same"] == 149
    )
    first_keys = []
    for room in ("room-a", "room-b"):
        first_by_key = {}
        for move in read(output / ("trial-" + room + ".json")):
            first_by_key.setdefault(move["key"], move)
        first_keys.append(first_by_key)
    shared = first_keys[0].keys() & first_keys[1].keys()
    example = []
    if shared:
        key = min(
            shared, key=lambda k: (max(keys[k]["frame"] for keys in first_keys), k)
        )
        example = [keys[key] for keys in first_keys]
        displacements = [m["after"].index(0) - m["before"].index(0) for m in example]
        assert displacements[0] == -displacements[1]
    result = {
        "players": players,
        "reversed_key_example": example,
        "plain": checks,
        "complete": complete,
        "passed": passed,
    }
    write(output / "results.json", result)
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for arg in ("root", "refs", "sdk", "source", "output"):
        p.add_argument(arg, type=lambda s: Path(s).resolve())
    result = measure(**vars(p.parse_args()))
    for role, row in result["players"].items():
        print(
            role,
            [
                (k, v["won_s"], v["confirmed"], v["faults"][:1])
                for k, v in row["games"].items()
            ],
        )
    print("Plain click", result["plain"], "qualified circuit", result["passed"])
