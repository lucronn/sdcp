"""Score original camera packets and independently ask if a clicked square could be a mine."""

import argparse
import itertools
import json
import tarfile
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
import polars as pl
import z3
from PIL import Image

HERE = Path(__file__).resolve().parent
# Measured on the original 900 x 760 opening picture. The contestant locates
# its own grid and reads the digit shapes. This external check uses the colors
# of manually identified original printed numerals.
LEFT, TOP, PITCH, SIDE = 210, 140, 48, 10
INK = {1: (199, 113, 95), 2: (88, 146, 180), 3: (110, 201, 110), 4: (166, 85, 174)}
CLOSED, UNKNOWN = "#", "?"


def cells(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        assert image.size == (900, 760)
        rgb = np.asarray(image.convert("RGB"), dtype=np.int16)
    board = []
    for row in range(SIDE):
        for col in range(SIDE):
            y, x = TOP + row * PITCH, LEFT + col * PITCH
            tile = rgb[y : y + PITCH, x : x + PITCH]
            # Two independent color samples on the vertical bevel distinguish
            # the raised cover from the continuous dark border of an open tile.
            a = np.median(tile[13:35, 2], axis=0)
            b = np.median(tile[13:35, -3], axis=0)
            center = tile[5:40, 7:41]
            background = np.median(center.reshape(-1, 3), axis=0)
            if np.min(a - b) > 28 and np.min(a - background) > 13:
                board.append(CLOSED)
                continue
            border = np.median(tile[0, 13:35], axis=0)
            if np.min(background - border) < 18:
                return None
            delta = np.abs(center - background).max(axis=2)
            if delta.max() < 27:
                board.append(0)
                continue
            ink = center[delta > max(32, 0.74 * delta.max())]
            if len(ink) < 8:
                board.append(UNKNOWN)
                continue
            color = np.median(ink, axis=0)
            near = [
                n
                for n, reference in INK.items()
                if np.max(np.abs(color - reference)) < 18
            ]
            board.append(near[0] if len(near) == 1 else UNKNOWN)
    return tuple(board)


def constraints(board):
    solver = z3.Solver()
    hidden = {i: z3.Bool(f"s{i}") for i, state in enumerate(board) if state == CLOSED}
    for i, clue in enumerate(board):
        if type(clue) is not int:
            continue
        y, x = divmod(i, SIDE)
        neighbors = [
            v
            for j, v in hidden.items()
            if abs(j // SIDE - y) <= 1 and abs(j % SIDE - x) <= 1
        ]
        if neighbors:
            solver.add(z3.PbEq([(v, 1) for v in neighbors], clue))
        else:
            solver.add(clue == 0)
    return solver, hidden


def score(folder):
    archive = folder / "game.tar.gz"
    gateway = json.loads((folder / "gateway.json").read_bytes())
    pins = json.loads((HERE / "frozen.json").read_bytes())
    role, board_name = folder.name.split("-")
    assert gateway["notebook"] == pins[role]
    assert sha256(archive.read_bytes()).hexdigest() == gateway["archive_sha256"]
    with tarfile.open(archive) as tar:

        def raw(name):
            return tar.extractfile(name).read()

        @lru_cache(maxsize=512)
        def board(key):
            data = raw("pictures/" + key + ".jpg")
            assert sha256(data).hexdigest() == key
            return cells(data)

        turns = [json.loads(line) for line in raw("turns.jsonl").splitlines()]
        packets = json.loads(raw("pictures.json"))
        receipt = json.loads(raw("practice.json"))
        (game,) = json.loads(raw("gga_run_details.json"))["per_game_results"]
        (saved,) = pl.read_parquet(BytesIO(raw("submission.parquet"))).to_dicts()
        assert saved == receipt["gateway_row"] == gateway["parquet"]
        assert (
            receipt["notebook_sha256"] == pins[role]
            and receipt["practice_seed_salt"] == "visible-clues-" + board_name
        )
        assert (
            receipt["practice_date"]
            == {"a": "2027-02-01", "b": "2027-02-03", "c": "2027-02-05"}[board_name]
        )
        assert (
            receipt["seed"] == game["seed"]
            and receipt["game_s"] == game["elapsed_s"] == 60
        )
        assert (
            receipt["steps"]
            == game["steps"]
            == game["cadence_stats"]["replies"]
            == len(turns)
        )
        assert [p["frame"] for p in packets] == list(range(4, 1200, 4))
        assert not set(packets[0]["info"]) & {"title", "game_id", "genre"}
        assert [(p["frame"], p["image"]) for p in packets] == [
            (m["frame"], m["image_sha256"]) for m in turns
        ]
        clock = {round(t * 20): key for p in packets for t, key in p["recent"]}
        assert sorted(clock) == list(range(1, 1197))
        assert all(
            sha256(raw("pictures/" + k + ".jpg")).hexdigest() == k
            for k in set(clock.values())
        )
        assert board(packets[0]["image"]) == (CLOSED,) * 100
        assert (
            raw("pictures/" + packets[0]["image"] + ".jpg")
            == (folder / "opening.jpg").read_bytes()
        )
        assert (
            raw("pictures/" + packets[-1]["image"] + ".jpg")
            == (folder / "finish.jpg").read_bytes()
        )
        clean = all(
            game["cadence_stats"][k] == 0
            for k in ("refused", "dropped", "replaced", "relaunches", "reloads")
        )
        clean &= not (
            receipt["agent_errors"] or receipt["wall_capped_s"] or game["action_errors"]
        )
        clean &= (
            receipt["decision_grid"]["unobserved_points"] == 0
            and gateway["cadence"]["replies"] == 299
        )
        clicks = []
        for before, after in itertools.pairwise(turns):
            ack = after["previous"]
            clean &= (
                ack.get("ok") is True
                and ack["tool"] == before["tool"]
                and not any(ack.get(k) for k in ("dropped", "replaced", "error"))
            )
            clean &= (
                before["frame"]
                < ack["received_frame"]
                <= ack["run_frame"]
                <= after["frame"]
            )
            if before["tool"] == "skip":
                continue
            assert (
                before["tool"] == "click"
                and before["params"].get("button", "left") == "left"
            )
            px, py = before["params"]["x"], before["params"]["y"]
            col, row = (px - LEFT) // PITCH, (py - TOP) // PITCH
            assert 0 <= row < SIDE and 0 <= col < SIDE
            i = row * SIDE + col
            key = before["image_sha256"]
            state = board(key)
            assert state and state[i] == CLOSED
            solver, hidden = constraints(state)
            assert solver.check() == z3.sat, "Contradictory picture"
            possible = solver.check(hidden[i]) == z3.sat
            clicks.append(
                {
                    "seconds": before["seconds"],
                    "frame": before["frame"],
                    "cell": [row, col],
                    "picture": key,
                    "applied": ack["run_frame"],
                    "opening": len(clicks) == 0,
                    "mine_possible": possible,
                }
            )
        assert turns[-1]["tool"] == "skip"
        for index, click in enumerate(clicks):
            row, col = click["cell"]
            last_tick = (
                clicks[index + 1]["frame"] if index + 1 < len(clicks) else max(clock)
            )
            click["revealed_at_frame"] = None
            click["reveal_picture"] = None
            for t in range(click["applied"], last_tick + 1):
                visible = board(clock[t])
                if visible and type(visible[row * SIDE + col]) is int:
                    click.update(revealed_at_frame=t, reveal_picture=clock[t])
                    break
        pictures = {}
        for tick, key in clock.items():
            if key not in pictures:
                state = board(key)
                if state is not None:
                    pictures[key] = (sum(type(c) is int for c in state), tick)
        most = max(value[0] for value in pictures.values())
        tick, peak = min((t, k) for k, (n, t) in pictures.items() if n == most)
        end_key = clock[max(clock)]
        state = board(end_key)
        forced_finish = False
        finish = None
        if state and UNKNOWN not in state and CLOSED in state:
            solver, hidden = constraints(state)
            # The unchanged opening picture displays 20 flags on all three boards.
            solver.add(z3.PbEq([(v, 1) for v in hidden.values()], 20))
            if solver.check() == z3.sat:
                may_be_mine = sum(solver.check(v) == z3.sat for v in hidden.values())
                known_mines = sum(
                    solver.check(z3.Not(v)) == z3.unsat for v in hidden.values()
                )
                finish = {
                    "covered": len(hidden),
                    "certain_mines": known_mines,
                    "certain_safe": len(hidden) - may_be_mine,
                    "ambiguous": may_be_mine - known_mines,
                }
                forced_finish = known_mines == len(hidden)
        return {
            "seed": receipt["seed"],
            "notebook": receipt["notebook_sha256"],
            "turns": len(turns),
            "clean": bool(clean),
            "raw_score": game["score"],
            "saved_score": saved["score"],
            "pictures": len(clock),
            "picture_sequence_sha256": sha256(
                b"".join(bytes.fromhex(clock[t]) for t in sorted(clock))
            ).hexdigest(),
            "distinct_pictures": len(set(clock.values())),
            "clicks": clicks,
            "forced_reveals": sum(
                not c["mine_possible"] for c in clicks if not c["opening"]
            ),
            "after_opening_without_proof": sum(
                c["mine_possible"] for c in clicks if not c["opening"]
            ),
            "most_readable_open": most,
            "peak_seconds": tick / 20,
            "peak_picture": peak,
            "final_picture": end_key,
            "confirmed_reveals": sum(
                c["revealed_at_frame"] is not None for c in clicks
            ),
            "final_constraints": finish,
            "remaining_proven_mines": forced_finish,
            "final_open": sum(type(c) is int for c in state) if state else None,
        }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    data = score(args.folder)
    dest = args.folder / "score.json"
    if args.record:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    else:
        assert json.loads(dest.read_bytes()) == data
    print(
        {k: v for k, v in data.items() if k != "clicks"}, "clicks", len(data["clicks"])
    )
