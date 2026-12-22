"""Read original game pictures and check every nonopening square against its printed clues."""

import argparse
from bisect import bisect_left
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import numpy as np
from PIL import Image
import polars as pl
import z3

HERE = Path(__file__).resolve().parent
HELP = HERE.parent / "visible-help"
sys.path.insert(0, str(HELP))
from score import CLOSED, UNKNOWN, Observer, cells, constraints, load

from pair import BOARDS

BOMB = "bomb"


class Game:
    """Use delivered timestamps, including holes if a runner misses a decision."""
    def __init__(self, folder):
        receipt = load(folder / "gateway.json")
        path = folder / "game.tar.gz"
        assert sha256(path.read_bytes()).hexdigest() == receipt["archive_sha256"]
        with tarfile.open(path) as archive:
            def raw(name):
                return archive.extractfile(name).read()
            self.turns = [json.loads(s) for s in raw("turns.jsonl").splitlines()]
            packets = json.loads(raw("pictures.json"))
            self.practice = json.loads(raw("practice.json"))
            (self.organizer,) = json.loads(raw("gga_run_details.json"))["per_game_results"]
            (self.saved,) = pl.read_parquet(BytesIO(raw("submission.parquet"))).to_dicts()
            self.clock = {}
            for p, t in zip(packets, self.turns, strict=True):
                assert (p["frame"], p["image"]) == (t["frame"], t["image_sha256"])
                for seconds, key in p["recent"]:
                    tick = round(seconds * 20)
                    assert self.clock.setdefault(tick, key) == key
                assert self.clock[p["frame"]] == p["image"]
            self.jpegs = {key: raw("pictures/" + key + ".jpg") for key in set(self.clock.values())}
        assert all(sha256(data).hexdigest() == k for k, data in self.jpegs.items())
        assert not {"title","game_id","genre"}.intersection(packets[0]["info"])
        assert self.saved == self.practice["gateway_row"] == receipt["parquet"]
        assert self.practice["notebook_sha256"] == receipt["notebook"]
        assert self.practice["seed"] == self.organizer["seed"] == receipt["seed"]
        assert len(self.turns) == self.organizer["steps"] == self.practice["steps"]
        assert (folder / "opening.jpg").read_bytes() == self.jpegs[packets[0]["image"]]
        assert (folder / "finish.jpg").read_bytes() == self.jpegs[packets[-1]["image"]]


@dataclass(frozen=True)
class View:
    board: tuple
    flags: frozenset
    pressed: bool
    win: bool
    loss: bool

    @property
    def opened(self):
        return sum(v not in (CLOSED, BOMB) for v in self.board)


class Reader:
    def __init__(self, additional_readings=None):
        self.old = Observer(HELP)
        self.flag_faces = [self.old.flag]
        self.win_faces = []
        self.loss_faces = []
        self.bombs = []
        previous = HERE.parent / "flag-finish"
        self.add_win((previous / "first/finish.jpg").read_bytes())
        # Additional typefaces or emoji are external annotations of actual camera
        # captures. No witness files are included in the entrant.
        manifests = [HERE / "readings.json"]
        if additional_readings is not None:
            manifests.append(additional_readings)
        for manifest in manifests:
            self.load_witnesses(manifest)

    def load_witnesses(self, manifest):
        for item in load(manifest):
            data = (manifest.parent / item["file"]).read_bytes()
            assert sha256(data).hexdigest() == item["picture"]
            if item["kind"] == "flag":
                self.flag_faces.append(self.old.face(self.old.image(data), item["cell"]))
            elif item["kind"] == "win":
                self.add_win(data)
            elif item["kind"] == "loss":
                assert item["text"] == "BOOM! Game Over!"
                image = self.old.image(data)
                self.loss_faces.append(image[93:128, 300:600])
                self.bombs.append(self.old.face(image, item["bomb_cell"]))
            else:
                raise ValueError(item["kind"])

    def add_win(self, data):
        image = self.old.image(data)
        crop = image[93:128, 300:600]
        assert (crop[:, :, 0] - crop[:, :, 1] > 44).sum() > 90
        self.win_faces.append(crop)

    def read(self, data):
        board = cells(data)
        if board is None:
            return None
        board = list(board)
        image = self.old.image(data)
        for i, value in enumerate(board):
            if value == UNKNOWN:
                row, col = divmod(i, 10)
                y, x = 140 + 48 * row, 210 + 48 * col
                ink = image[y+5:y+40, x+7:x+41].max(axis=2) < 100
                if np.count_nonzero(ink != self.old.five) <= 3:
                    board[i] = 5
        # An unknown numeral can still be counted as a pictured reveal. Its
        # constraint is omitted and can never authorize an otherwise unsafe input.
        flags = set()
        for i, value in enumerate(board):
            if value != CLOSED:
                continue
            face = self.old.face(image, i)
            marked = min(np.abs(face - template).mean() for template in self.flag_faces)
            plain = np.abs(face - self.old.plain).mean()
            if marked < 8 and plain - marked > 7:
                flags.add(i)
            elif plain > 8 or marked - plain < 7:
                return None
        upper = image[631:634, 233:266].mean()
        lower = image[666:669, 233:266].mean()
        assert abs(upper - lower) > 28
        heading = image[93:128, 300:600]
        red_pixels = (heading[:, :, 0] - heading[:, :, 1] > 44).sum()
        win = min(np.abs(heading - sample).mean() for sample in self.win_faces) < 3
        loss = any(np.abs(heading - sample).mean() < 3 for sample in self.loss_faces)
        if red_pixels >= 60 and not (win or loss):
            raise ValueError("Inspect the unrecognized lettering above the field.")
        if loss:
            for i in range(len(board)):
                face = self.old.face(image, i)
                if any(np.abs(face - bomb).mean() < 7 for bomb in self.bombs):
                    board[i] = BOMB
            assert board.count(BOMB) == 20
        return View(tuple(board), frozenset(flags), bool(upper < lower), bool(win), bool(loss))


def proved(view, target, mine):
    solver, hidden = constraints(view.board)
    solver.add(*(hidden[i] for i in view.flags))
    assert solver.check() == z3.sat and target in hidden
    return solver.check(z3.Not(hidden[target]) if mine else hidden[target]) == z3.unsat


def outcome(folder, reader, *, study=HERE, schedule=BOARDS):
    game = Game(folder)
    roles = load(study / "frozen.json")
    calibration = folder.name in ("calibration", "packaged-repeat")
    role = "trial" if calibration else folder.name
    assert game.practice["notebook_sha256"] == roles[role]
    if not calibration:
        letter = folder.parent.name
        assert game.practice["practice_date"] == schedule[letter]
        assert game.practice["practice_seed_salt"] == "pennant-" + letter
    views = {k: reader.read(image) for k, image in game.jpegs.items()}
    ordered = sorted(game.clock)
    win_ticks = [t for t in ordered if views[game.clock[t]] and views[game.clock[t]].win]
    first_win = win_ticks[0] if win_ticks else None
    loss_tick = next((t for t in ordered if views[game.clock[t]] and views[game.clock[t]].loss), None)
    assert not (first_win and loss_tick)
    valid = [views[game.clock[t]] for t in ordered if views[game.clock[t]] is not None]
    final = views[game.clock[ordered[-1]]]
    turns = game.turns
    cadence = game.organizer["cadence_stats"]
    clean = (len(turns) == cadence["replies"] == 299 and len(ordered) == 1196
             and not game.practice["agent_errors"] and not game.organizer["action_errors"]
             and not game.practice["wall_capped_s"]
             and not any(cadence[k] for k in ("refused","replaced","dropped","reloads","relaunches")))
    moves = []
    for t, follow in zip(turns, turns[1:]):
        ack = follow["previous"]
        ack_ok = (ack.get("ok") is True and ack.get("tool") == t["tool"]
                  and not any(ack.get(k) for k in ("dropped","error","replaced"))
                  and t["frame"] < ack.get("run_frame", -1) <= follow["frame"])
        clean &= ack_ok
        if t["tool"] == "skip":
            continue
        assert t["tool"] == "click" and t["params"].get("button","left") == "left"
        x, y = t["params"]["x"], t["params"]["y"]
        view = views[t["image_sha256"]]
        if 200 <= x < 300 and 630 <= y < 670:
            kind, index = "button", None
        elif 600 <= x < 700 and 630 <= y < 670:
            kind, index = "help", None
        else:
            row, col = (y-140)//48, (x-210)//48
            assert 0 <= row < 10 and 0 <= col < 10
            index = 10*row+col
            kind = "mark" if view and view.pressed else "reveal"
        item = dict(frame=t["frame"], before=t["image_sha256"], applied=ack.get("run_frame"),
                    kind=kind, cell=index, receipt=bool(ack_ok))
        if index is not None:
            item["opening"] = not moves
            item["proved"] = (bool(view and index not in view.flags and view.board[index] == CLOSED
                                   and proved(view, index, kind == "mark")) if moves else None)
        moves.append(item)
    for n, item in enumerate(moves):
        view = views[item["before"]]
        start = item["applied"] or item["frame"]
        limit = moves[n+1]["frame"] if n+1 < len(moves) else ordered[-1]
        item["response"] = None
        if view is None or not item["receipt"]:
            continue
        for tick in ordered[bisect_left(ordered, start):bisect_left(ordered, limit+1)]:
            after = views[game.clock[tick]]
            if after is None:
                continue
            kind, index = item["kind"], item["cell"]
            if kind == "button":
                ok = not view.pressed and after.pressed and (view.board, view.flags)==(after.board, after.flags)
            elif kind == "help":
                ok = view.board==after.board and view.flags < after.flags and len(after.flags-view.flags)==1
            elif kind == "mark":
                ok = after.flags==view.flags|{index} and after.board==view.board
            else:
                ok = view.board[index]==CLOSED and after.board[index]!=CLOSED
            if ok:
                item["response"] = tick
                break
    assert turns[-1]["tool"] == "skip"
    return dict(seed=game.practice["seed"], decisions=len(turns), pictures=len(ordered), clean=bool(clean),
                final_open=final.opened if final else None, final_flags=len(final.flags) if final else None,
                peak_open=max((v.opened for v in valid), default=None), unread_pictures=len(ordered)-len(valid),
                win_tick=first_win, win_seconds=first_win/20 if first_win else None,
                loss_seconds=loss_tick/20 if loss_tick else None,
                raw=game.organizer["score"], saved=game.saved["score"],
                relay_median_ms=round(float(np.median([t["relay_ms"] for t in turns])), 2),
                relay_p95_ms=round(float(np.percentile([t["relay_ms"] for t in turns], 95)), 2),
                confirmed=all(m["response"] is not None for m in moves),
                unproved=sum(m.get("proved") is False for m in moves), moves=moves)


def compare():
    reader = Reader()
    summary = {}
    for letter in BOARDS:
        folder = HERE / "linux" / letter
        host = load(folder / "host.json")
        assert host["arch"] == "x86_64" and host["board"] == letter
        assert host["workflow"] == "50942239080" and host["attempt"] == "1"
        assert host["commit"].startswith("82b561d0") and host["chromium"]
        order = ("release", "trial") if letter in ("f", "h") else ("trial", "release")
        launches = [load(folder / role / "launch.json") for role in order]
        assert launches[0]["finished"] <= launches[1]["started"]
        scores = {}
        for role in ("release","trial"):
            path = HERE / "linux" / letter / role
            launch = load(path / "launch.json")
            assert launch["returncode"] == 0 and launch["board"] == letter and launch["role"] == role
            assert launch["notebook"] == load(HERE / "frozen.json")[role]
            row = outcome(path, reader)
            assert row == load(path / "score.json")
            scores[role] = row
        a,b = scores["release"], scores["trial"]
        assert a["seed"] == b["seed"]
        summary[letter] = dict(seed=a["seed"],
            opened=[a["final_open"], b["final_open"]], wins=[a["win_seconds"], b["win_seconds"]],
            losses=[a["loss_seconds"], b["loss_seconds"]],
            turns=[a["decisions"],b["decisions"]], marks=sum(m["kind"]=="mark" for m in b["moves"]),
            valid=all(s["clean"] and s["unread_pictures"] == 0 and s["unproved"]==0 and s["confirmed"] for s in scores.values()))
    qualifies = (all(v["valid"] and v["opened"][0] <= v["opened"][1]
                     and (v["wins"][0] is None or v["wins"][1] is not None) for v in summary.values())
                 and any(v["wins"][0] is None and v["wins"][1] is not None for v in summary.values()))
    return dict(boards=summary, qualified=qualifies)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, nargs="?")
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    report = outcome(args.folder, Reader()) if args.folder else compare()
    target = args.folder / "score.json" if args.folder else HERE / "results.json"
    if args.write:
        target.write_text(json.dumps(report, indent=2)+"\n")
    else:
        assert load(target)==report
    print({k:v for k,v in report.items() if k!="moves"})
