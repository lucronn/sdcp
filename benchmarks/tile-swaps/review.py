"""Replay the archived #379 replies and score the exchanges without loading a player."""
from argparse import ArgumentParser
from collections import Counter, deque
from hashlib import sha256
from itertools import groupby
import json
from math import ceil, dist
from pathlib import Path
from runpy import run_path
from statistics import mean
import sys
from types import SimpleNamespace


ARCHIVE = {
    "draw": "a89033b7b5d866c0ad60e291da44f55e70b2f46dd84e215fa9b4b6d6a4d8852b",
    "parent": "980809eef2a9ba6212e7fa469fbe5ec57f2e776dd69fd47a0763b0504be8399c",
    "revised": "f2b33b7f7772e675fba8481d0cefe231a7d575886949fdc83b9600b215ff879b",
}


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path}")
    return data


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class RecordedReplies:
    """Feed only the actual commands and timings back to the frozen referee."""

    def __init__(self, rows):
        self.pending = deque(reply for row in rows for reply in (*row["replies"], row["withheld"]))

    def send(self, packet):
        from gga.protocol import Observation
        self.observation = Observation(**packet)

    def poll(self, timeout):
        return bool(self.pending)

    def recv(self):
        from gga.protocol import validate
        reply = self.pending.popleft()
        info = self.observation.info
        params = validate(reply["tool"], reply["params"], info["width"], info["height"])
        return dict(tool=reply["tool"], params=params, ns=reply["ns"])


def replay(trials, report, draw, notebook):
    channel = RecordedReplies(report["windows"])
    rows = list(trials.measure(channel, draw["seed"], trials.COUNT))
    if channel.pending:
        raise ValueError("Unused replies at the end of the draw")
    for index, (actual, saved) in enumerate(zip(rows, report["windows"], strict=True)):
        if canonical(actual) != canonical(saved):
            raise ValueError(f"Layout, images, receipts or outcome changed at board {index + 1}")
    cases = [row["case"] for row in rows]
    expected = dict(seed=draw["seed"], notebook=notebook, referee=draw["generator"],
                    dependencies=trials.SOURCES, sdk=trials.SDK, fps=trials.FPS, delay=trials.GRID,
                    development=False, draw=sha256(canonical(cases)).hexdigest(), summary=trials.summarize(rows))
    for name, value in expected.items():
        if canonical(report[name]) != canonical(value):
            raise ValueError(f"Report mismatch for {name}")
    return rows


def scores(case):
    """Find maximal monochrome runs in every row and column, unioning intersections."""
    board, cols = case["board"][:], case["cols"]
    cells = range(len(board))
    lines = [cells[i:i + cols] for i in cells[::cols]] + [cells[i::cols] for i in range(cols)]

    def clear():
        matches = set()
        for line in lines:
            for _, indices in groupby(line, key=board.__getitem__):
                run = list(indices)
                if len(run) >= 3:
                    matches.update(run)
        return len(matches)

    if clear():
        raise ValueError("Already matched before exchange")
    legal = {}
    for line in lines:
        for i, j in zip(line, line[1:]):
            board[i], board[j] = board[j], board[i]
            count = clear()
            board[i], board[j] = board[j], board[i]
            if count:
                legal[i, j] = count
    if legal != {(i, j): n for i, j, n in case["legal"]} or max(legal.values()) != case["best"]:
        raise ValueError("Independent legal exchanges disagree with generator")
    return legal


def score(row, legal):
    case = row["case"]
    actions = [r for r in row["replies"] if r["tool"] != "skip"]
    if not actions:
        return 0
    expected = ["click", "click"] if case["gesture"] == "click" else ["drag"]
    if [a["tool"] for a in actions] != expected or any(
            a["params"].get("button", "left") != "left" for a in actions):
        raise ValueError("Wrong gesture")
    pitch = case["pitch"]
    left, top = case["origin"]

    def locate(params, suffix=""):
        point = params["x" + suffix], params["y" + suffix]
        for i in range(len(case["board"])):
            r, c = divmod(i, case["cols"])
            center = left + (c + .5) * pitch, top + (r + .5) * pitch
            if dist(center, point) <= pitch / 4:
                return i
        raise ValueError("Pointer missed a tile center")

    start = locate(actions[0]["params"])
    end = locate(actions[-1]["params"], "2" if len(actions) == 1 else "")
    return legal[tuple(sorted((start, end)))]


def p95(replies):
    values = sorted(reply["ns"] for reply in replies)
    return values[ceil(.95 * len(values)) - 1] / 1e6


def summarize(rows, tables, baseline):
    counts = [score(row, table) for row, table in zip(rows, tables, strict=True)]
    completed = []
    for row, count in zip(rows, counts):
        result = "legal" if count else "abstained"
        if (row["result"], row["score"]) != (result, count):
            raise ValueError("Independent move score differs from replay")
        if count:
            completed.append(row["case"])
    replies = [r for row in rows for r in (*row["replies"], row["withheld"])]
    blocked = [row for row in rows if row["withheld"]["tool"] != "skip"]
    return dict(legal=len(completed), abstentions=len(rows) - len(completed),
                optimal=sum(n == max(t.values()) for n, t in zip(counts, tables)),
                by_gesture=Counter(c["gesture"] for c in completed),
                by_viewport=Counter("%dx%d" % c["size"] for c in completed),
                clears_by_size=Counter(n for n in counts if n), tiles=sum(counts),
                mean_tiles=mean(counts), mean_gain_over_uniform_legal=mean(counts) - baseline,
                withheld=len(rows) - len(blocked), failed_controls=len(blocked),
                failures_by_condition=Counter(row["case"]["blocked"] for row in blocked),
                decisions=len(replies), late=sum(r["late"] for r in replies),
                p95_ms=p95(row["replies"][0] for row in rows), all_p95_ms=p95(replies))


def review(lab, bench, kit):
    draw = json.loads(checked(lab / "draw.json", ARCHIVE["draw"]))
    freeze = json.loads(checked(lab / "freeze.json", draw["freeze"]))
    generator = Path(__file__).resolve().with_name("trials.py")
    checked(generator, draw["generator"])
    trials = SimpleNamespace(**run_path(str(generator)))
    for root, files in ((bench, trials.SOURCES), (bench, freeze["readers"]), (kit / "gga", trials.SDK)):
        for name, digest in files.items():
            checked(root / name, digest)
    sys.path.insert(0, str(kit.resolve()))
    reports = {}
    runs = {}
    for name, build in (("parent", "parent"), ("revised", "trial")):
        reports[name] = json.loads(checked(lab / f"{name}.json", ARCHIVE[name]))
        runs[name] = replay(trials, reports[name], draw, freeze["notebooks"][build])
    if reports["parent"]["draw"] != reports["revised"]["draw"]:
        raise ValueError("Unpaired draws")
    tables = [scores(row["case"]) for row in runs["parent"]]
    baseline = mean(mean(t.values()) for t in tables)
    parent = summarize(runs["parent"], tables, baseline)
    revised = summarize(runs["revised"], tables, baseline)
    gains = [b["score"] - a["score"] for a, b in zip(runs["parent"], runs["revised"], strict=True)]
    return dict(seed=draw["seed"], draw=reports["parent"]["draw"], notebooks=freeze["notebooks"],
                boards=len(tables), legal_options=sum(map(len, tables)),
                boards_with_different_scores=sum(len(set(t.values())) > 1 for t in tables),
                max_tiles=sum(max(t.values()) for t in tables), uniform_legal_mean_tiles=baseline,
                controls=Counter(r["case"]["blocked"] for r in runs["parent"]),
                parent=parent, revised=revised, improved=sum(g > 0 for g in gains),
                regressed=sum(g < 0 for g in gains), legal_gain=revised["legal"] - parent["legal"],
                tiles_gained=sum(gains), passed=reports["revised"]["summary"]["passed"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("lab", "bench", "kit"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(review(args.lab, args.bench, args.kit), separators=(",", ":")))
