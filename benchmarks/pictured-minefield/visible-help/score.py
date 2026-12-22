"""Reconstruct the board, both hint counters, the new flags and every clicked square."""

import argparse
import itertools
import json
import sys
import tarfile
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
import polars as pl
import z3
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import CLOSED, LEFT, PITCH, SIDE, TOP, UNKNOWN, cells, constraints

GAMES = ("probe", "calibration", "incumbent-d", "trial-d", "trial-e", "incumbent-e")


def load(path):
    return json.loads(path.read_bytes())


class Game:
    def __init__(self, folder):
        receipt = load(folder / "gateway.json")
        archive = folder / "game.tar.gz"
        assert sha256(archive.read_bytes()).hexdigest() == receipt["archive_sha256"]
        with tarfile.open(archive) as tar:

            def raw(name):
                return tar.extractfile(name).read()

            self.turns = [json.loads(s) for s in raw("turns.jsonl").splitlines()]
            packets = json.loads(raw("pictures.json"))
            self.practice = json.loads(raw("practice.json"))
            (self.organizer,) = json.loads(raw("gga_run_details.json"))[
                "per_game_results"
            ]
            (self.saved,) = pl.read_parquet(
                BytesIO(raw("submission.parquet"))
            ).to_dicts()
            self.clock = {
                round(t * 20): key for packet in packets for t, key in packet["recent"]
            }
            self.jpegs = {
                key: raw("pictures/" + key + ".jpg") for key in set(self.clock.values())
            }
        assert self.saved == self.practice["gateway_row"] == receipt["parquet"]
        assert self.practice["source_sha256"] == receipt["agent"]
        assert self.practice["notebook_sha256"] == receipt["notebook"]
        assert all(sha256(data).hexdigest() == key for key, data in self.jpegs.items())
        assert (
            len(self.turns)
            == len(packets)
            == self.organizer["steps"]
            == self.practice["steps"]
        )
        assert self.organizer["seed"] == self.practice["seed"] == receipt["seed"]
        assert [p["frame"] for p in packets] == list(
            range(4, 4 * len(self.turns) + 1, 4)
        )
        assert sorted(self.clock) == list(range(1, 4 * len(packets) + 1))
        assert not {"title", "game_id", "genre"}.intersection(packets[0]["info"])
        for t, p in zip(self.turns, packets, strict=True):
            assert (t["frame"], t["image_sha256"]) == (p["frame"], p["image"])
            assert self.clock[t["frame"]] == p["image"]
        assert (folder / "opening.jpg").read_bytes() == self.jpegs[packets[0]["image"]]
        assert (folder / "finish.jpg").read_bytes() == self.jpegs[packets[-1]["image"]]


@dataclass(frozen=True)
class View:
    board: tuple
    flags: frozenset
    remaining: int
    flags_left: int

    @property
    def opened(self):
        return sum(type(s) is int for s in self.board)


class Observer:
    def __init__(self, folder):
        self.extra_clue = load(folder / "extra-clue.json")
        data = (folder / "printed-five.png").read_bytes()
        assert sha256(data).hexdigest() == self.extra_clue["crop_sha256"]
        with Image.open(BytesIO(data)) as chip:
            self.five = np.asarray(chip.convert("RGB")).max(axis=2) < 100
        assert self.five.sum() > 20
        calibration = Game(folder / "calibration")
        labels = load(folder / "counter-witnesses.json")
        self.samples = {}
        for label, witness in labels.items():
            tick = witness["frame"]
            assert calibration.clock[tick] == witness["picture"]
            image = self.image(calibration.jpegs[witness["picture"]])
            self.samples[int(label)] = self.printed_counts(image)
        probe = Game(folder / "probe")
        key = probe.clock[max(probe.clock)]
        self.flag = self.face(self.image(probe.jpegs[key]), 1)
        self.plain = self.face(self.image(probe.jpegs[probe.clock[1]]), 1)

    @staticmethod
    def image(data):
        with Image.open(BytesIO(data)) as image:
            assert image.size == (900, 760)
            return np.asarray(image.convert("RGB"), dtype=np.int16)

    @staticmethod
    def face(img, i):
        r, c = divmod(i, 10)
        y, x = TOP + r * PITCH, LEFT + c * PITCH
        return img[y + 8 : y + 40, x + 8 : x + 40]

    @staticmethod
    def printed_counts(img):
        # Independent, fixed-viewport samples of the manually read original footer.
        return (img[637:665, 670:694], img[637:665, 521:564])

    def read(self, data):
        board = cells(data)
        if board is None:
            return None
        image = self.image(data)
        if UNKNOWN in board:
            board = list(board)
            for index, clue in enumerate(board):
                if clue != UNKNOWN:
                    continue
                row, col = divmod(index, SIDE)
                x, y = LEFT + col * PITCH, TOP + row * PITCH
                ink = image[y + 5 : y + 40, x + 7 : x + 41].max(axis=2) < 100
                if np.count_nonzero(ink != self.five) > 3:
                    return None
                board[index] = 5
            board = tuple(board)
        counters = []
        for k, crop in enumerate(self.printed_counts(image)):
            diffs = sorted(
                (np.abs(crop - templates[k]).mean(), n)
                for n, templates in self.samples.items()
            )
            if diffs[0][0] > 5 or diffs[1][0] - diffs[0][0] < 2:
                return None
            counters.append(diffs[0][1])
        flags = set()
        for i, tile in enumerate(board):
            if tile != CLOSED:
                continue
            face = self.face(image, i)
            flag_error = np.abs(face - self.flag).mean()
            cover_error = np.abs(face - self.plain).mean()
            if flag_error < 6 and cover_error - flag_error > 9:
                flags.add(i)
            elif cover_error > 6 or flag_error - cover_error < 9:
                return None
        return View(board, frozenset(flags), counters[0], 17 + counters[1])


def can_hold_mine(view, tile, flags):
    solver, hidden = constraints(view.board)
    solver.add(*(hidden[i] for i in flags))
    assert solver.check() == z3.sat, "Contradictory visual evidence"
    return solver.check(hidden[tile]) == z3.sat


def outcome(folder, observer):
    game = Game(folder)
    name = folder.name
    pins = load(HERE / "frozen.json")
    identity = (
        "probe"
        if name == "probe"
        else ("incumbent" if name.startswith("incumbent") else "trial")
    )
    assert game.practice["notebook_sha256"] == pins[identity]
    old = name in ("probe", "calibration")
    letter = "b" if old else name[-1]
    day = {"b": "03", "d": "07", "e": "09"}[letter]
    assert game.practice["practice_date"] == "2027-02-" + day
    assert (
        game.practice["practice_seed_salt"]
        == ("visible-clues-" if old else "visible-help-") + letter
    )
    duration = 12 if name == "probe" else 60
    turns = game.turns
    if not old:
        launch = load(folder / "launch.json")
        assert launch["notebook"] == pins[identity] and launch["game"] == name
    assert game.practice["game_s"] == game.organizer["elapsed_s"] == duration
    stats = game.organizer["cadence_stats"]
    clean = len(turns) == duration * 5 - 1 == stats["replies"] and all(
        stats[k] == 0
        for k in ("refused", "dropped", "replaced", "reloads", "relaunches")
    )
    clean &= not (
        game.organizer["action_errors"]
        or game.practice["agent_errors"]
        or game.practice["wall_capped_s"]
    )
    views = {k: observer.read(data) for k, data in game.jpegs.items()}
    first = views[game.clock[1]]
    assert first == View((CLOSED,) * 100, frozenset(), 3, 20)
    moves = []
    for before, after in itertools.pairwise(turns):
        ack = after["previous"]
        clean &= (
            ack["ok"] is True
            and ack["tool"] == before["tool"]
            and not any(ack.get(k) for k in ("replaced", "dropped", "error"))
            and before["frame"]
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
        x, y = before["params"]["x"], before["params"]["y"]
        item = {
            "frame": before["frame"],
            "applied": ack["run_frame"],
            "before": before["image_sha256"],
        }
        if 600 <= x < 700 and 630 <= y < 670:
            item.update(kind="help")
        else:
            col, row = (x - LEFT) // PITCH, (y - TOP) // PITCH
            assert 0 <= row < SIDE and 0 <= col < SIDE
            item.update(kind="square", cell=row * SIDE + col)
        moves.append(item)
    assert turns[-1]["tool"] == "skip"
    for j, item in enumerate(moves):
        before = views[item["before"]]
        assert before is not None
        after_tick = moves[j + 1]["frame"] if j + 1 < len(moves) else max(game.clock)
        item.update(response=None)
        if item["kind"] == "square":
            cell = item["cell"]
            assert before.board[cell] == CLOSED and cell not in before.flags
            item["opening"] = j == 0
            item["safe_with_flags"] = not can_hold_mine(before, cell, before.flags)
            item["safe_without_flags"] = not can_hold_mine(before, cell, ())
        else:
            assert before.remaining > 0
        for tick in range(item["applied"], after_tick + 1):
            key = game.clock[tick]
            view = views[key]
            if view is None:
                continue
            if item["kind"] == "square":
                if type(view.board[item["cell"]]) is not int:
                    continue
            else:
                added = view.flags - before.flags
                if not (
                    view.board == before.board
                    and len(added) == 1
                    and before.flags < view.flags
                    and view.remaining == before.remaining - 1
                    and view.flags_left == before.flags_left - 1
                ):
                    continue
                item.update(
                    flag=next(iter(added)),
                    help_left=view.remaining,
                    flags_left=view.flags_left,
                )
            item.update(response=tick, after=key)
            break
    usable = [
        (view.opened, tick, key)
        for tick, key in game.clock.items()
        if (view := views[key]) is not None
    ]
    peak = max(n for n, t, k in usable)
    tick, key = min((t, k) for n, t, k in usable if n == peak)
    final = views[game.clock[max(game.clock)]]
    # 100 total squares and the original displayed budget of 20 mines.
    # A complete readable board must also satisfy every printed neighbor count.
    won = False
    if final and final.opened == 80:
        solver, hidden = constraints(final.board)
        solver.add(*(hidden.values()))
        won = solver.check() == z3.sat
    final_constraints = None
    if final:
        solver, hidden = constraints(final.board)
        solver.add(*(hidden[i] for i in final.flags))
        if hidden:
            solver.add(z3.PbEq([(v, 1) for v in hidden.values()], 20))
        if solver.check() == z3.sat:
            safe = sorted(i for i, v in hidden.items() if solver.check(v) == z3.unsat)
            mines = sorted(
                i for i, v in hidden.items() if solver.check(z3.Not(v)) == z3.unsat
            )
            final_constraints = {
                "covered": len(hidden),
                "certain_safe": safe,
                "certain_mines": mines,
            }
    after_open = [m for m in moves if m["kind"] == "square" and not m["opening"]]
    return {
        "name": name,
        "seed": game.practice["seed"],
        "notebook": pins[identity],
        "seconds": duration,
        "turns": len(turns),
        "clean": bool(clean),
        "raw": game.organizer["score"],
        "saved": game.saved["score"],
        "frames": len(game.clock),
        "distinct": len(game.jpegs),
        "unread_frames": sum(views[k] is None for k in game.clock.values()),
        "peak_open": peak,
        "peak_frame": tick,
        "peak_picture": key,
        "final_open": final.opened if final else None,
        "verified_win": won,
        "final_constraints": final_constraints,
        "help_clicks": sum(m["kind"] == "help" for m in moves),
        "response_for_every_click": all(m["response"] is not None for m in moves),
        "proved_after_opening": sum(m["safe_with_flags"] for m in after_open),
        "needed_flags": sum(
            m["safe_with_flags"] and not m["safe_without_flags"] for m in after_open
        ),
        "unproved_after_opening": sum(not m["safe_with_flags"] for m in after_open),
        "moves": moves,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("names", nargs="*")
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    observer = Observer(HERE)
    for name in args.names or GAMES:
        if name not in GAMES:
            cli.error("Unknown game")
        row = outcome(HERE / name, observer)
        path = HERE / name / "score.json"
        if args.record:
            path.write_text(json.dumps(row, indent=2) + "\n")
        else:
            assert row == load(path)
        print(
            name,
            {
                k: row[k]
                for k in (
                    "turns",
                    "clean",
                    "peak_open",
                    "help_clicks",
                    "needed_flags",
                    "unread_frames",
                    "verified_win",
                )
            },
        )
