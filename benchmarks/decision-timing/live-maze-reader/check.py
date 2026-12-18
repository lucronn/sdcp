"""Reconcile clocks in the playing participant against the original organizer receipts."""
from collections import Counter
from copy import deepcopy
import gzip
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
CLOCKS = ("wall", "cpu")
PARENTS = {"navigator": "participant", "scene": "navigator", "normalize": "scene",
           "read_hud": "scene", "read_tiles": "scene", "decode": "scene",
           "changed_strips": "normalize", "resize": "normalize", "rows": "normalize"}
ORDER = ["off_line", "blarglike"]


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def percentile(values, q):
    return sorted(values)[ceil(len(values) * q) - 1]


def measure(raw, turn):
    assert (raw["frame"], raw["seconds"], raw["image"], raw["action"]) == (
        turn["frame"], turn["seconds"], turn["sha256"], turn["action"])
    assert len(raw["image"]) == 64 and not raw["unfinished_gc"]
    end = raw["end"]
    assert len(end) == 2 and all(type(x) is int and x > 0 for x in end)
    assert end[0] <= turn["wall_ns"] <= round(turn["relay_ms"] * 1e6) + 500
    assert end[1] <= turn["cpu_ns"]
    nodes = [["participant", None, [0, 0], end]]
    last_child = {}
    spans = raw["spans"]
    for i, (name, parent, start, stop) in enumerate(spans):
        assert type(parent) is int and -1 <= parent < i
        owner, _, lower, upper = nodes[parent + 1]
        assert PARENTS[name] == owner
        assert len(start) == len(stop) == 2
        for k in range(2):
            assert type(start[k]) is type(stop[k]) is int
            assert lower[k] <= last_child.get(parent, lower)[k] <= start[k] <= stop[k] <= upper[k]
        nodes.append([name, parent + 1, start, stop])
        last_child[parent] = stop
    counts = Counter(n[0] for n in nodes)
    assert counts["navigator"] == 1 and counts["scene"] in (0, 1)
    for name in ("decode", "normalize", "read_tiles", "read_hud"):
        assert counts[name] <= counts["scene"]
    inc = {name: [0, 0] for name in ["participant", *PARENTS]}
    exc = deepcopy(inc)
    gc_sum = [0, 0]
    gc_by_stage = {name: [0, 0] for name in inc}
    previous = [0, 0]
    for gen, start, stop, collected in raw["gc"]:
        assert gen in (0, 1, 2) and type(collected) is int and collected >= 0
        for k in range(2):
            assert previous[k] <= start[k] <= stop[k] <= end[k]
            gc_sum[k] += stop[k] - start[k]
        previous = stop
    for name, parent_index, start, stop in nodes:
        for k in range(2):
            dt = stop[k] - start[k]
            inc[name][k] += dt
            exc[name][k] += dt
            overlap = sum(max(0, min(stop[k], b[k]) - max(start[k], a[k])) for _, a, b, _ in raw["gc"])
            gc_by_stage[name][k] += overlap
            if parent_index is not None:
                parent = nodes[parent_index][0]
                exc[parent][k] -= dt
                gc_by_stage[parent][k] -= overlap
    for k in range(2):
        assert all(0 <= gc_by_stage[n][k] <= exc[n][k] <= inc[n][k] for n in exc)
        assert sum(v[k] for v in exc.values()) == end[k]
        assert sum(v[k] for v in gc_by_stage.values()) == gc_sum[k]
    return dict(frame=raw["frame"], end=end, counts=counts, inclusive=inc, exclusive=exc,
                gc=gc_sum, gc_by_stage=gc_by_stage, relay_ms=turn["relay_ms"])


def confirm_game(game, files):
    receipt = game["receipt"]
    assert receipt["game_s"] == 30 and receipt["practice_request_builder"] == "reuse-tool-catalog"
    assert receipt["gateway_row"] in files["parquet"] and receipt["wall_capped_s"] is None
    assert not any(receipt[k] for k in ("dropped", "refused", "agent_errors"))
    turns = game["turns"]
    frames = [t["frame"] for t in turns]
    schedule = set(range(4, 600, 4))
    assert frames == sorted(set(frames)) and set(frames) <= schedule
    assert len(frames) == receipt["steps"] and sorted(schedule - set(frames)) == game["missing"]
    for t, following in zip(turns, turns[1:]):
        ack = following["previous"]
        assert ack["tool"] == t["action"][0] and ack["ok"] and not ack["error"] and ack["frame"] == following["frame"]
    return dict(received=len(turns), missing=game["missing"])


def compare_pair(files, events, earlier):
    assert list(files["games"]) == ORDER and list(earlier["games"])[:2] == ORDER
    for key in ("agent", "notebook"):
        assert files[key] == earlier[key]
    assert [row["game_id"] for row in files["parquet"]] == ORDER
    games = {name: confirm_game(files["games"][name], files) for name in ORDER}
    maze = files["games"]["blarglike"]
    turns = maze["turns"]
    rows = [measure(r, t) for r, t in zip(events, turns, strict=True)]
    assert rows
    before = earlier["games"]["blarglike"]["turns"]
    same_opening = len(turns) >= 5 and all(
        (a["frame"], a["sha256"], a["action"]) == (b["frame"], b["sha256"], b["action"])
        for a, b in zip(turns[:5], before[:5], strict=True))
    assert all(any(r["counts"][stage] for r in rows) for stage in PARENTS)
    gc_rows = [r for r in rows if r["gc"][1] > 0]
    aggregate = {stage: sum(r["exclusive"][stage][1] for r in rows) for stage in rows[0]["exclusive"]}

    def detail(r):
        i = rows.index(r)
        end = rows[i + 1]["frame"] if i + 1 < len(rows) else 600
        return dict(frame=r["frame"], end_ns=r["end"], relay_ms=r["relay_ms"], following_missing=list(range(r["frame"] + 4, end, 4)),
                    inclusive_cpu_ns={name: span[1] for name, span in r["inclusive"].items()},
                    exclusive_cpu_ns={name: span[1] for name, span in r["exclusive"].items()},
                    gc_ns=r["gc"], gc_by_stage_cpu_ns={k: v[1] for k, v in r["gc_by_stage"].items() if v[1]})
    receipt = maze["receipt"]
    peak = (receipt.get("practice_score") or {}).get("picture") or receipt.get("displayed_peak")
    assert peak and any(t["frame"] == peak["frame"] and t["hud"] and t["hud"]["score"] == peak["score"] for t in turns)
    return dict(games=games, maze_pictured_peak=peak["score"], maze_floor_at_peak=peak["floor"],
                notebook=files["notebook"], same_five_opening_pictures_and_controls=same_opening,
                previous_frame20_cpu_ns=next(t["cpu_ns"] for t in before if t["frame"] == 20),
                frame20=next((detail(r) for r in rows if r["frame"] == 20), None),
                slowest_cpu=detail(max(rows, key=lambda r: r["end"][1])),
                before_gap=[detail(r) for a, r in enumerate(rows[:-1]) if rows[a + 1]["frame"] != r["frame"] + 4],
                maze_median_cpu_ns=int(median(r["end"][1] for r in rows)),
                maze_p95_cpu_ns=percentile([r["end"][1] for r in rows], .95),
                aggregate_exclusive_cpu_ns=aggregate, gc_turns=len(gc_rows),
                total_gc_cpu_ns=sum(r["gc"][1] for r in rows),
                slowest_gc=detail(max(gc_rows, key=lambda r: r["gc"][1])) if gc_rows else None)


def check(here):
    output = {}
    for host in ("mac", "linux"):
        files = read(here / (host + "-circuit.json.gz"))
        earlier = read(here.parent / "race-request-preparation" / (host + "-circuit.json.gz"))
        events = [json.loads(line) for line in gzip.decompress((here / (host + "-stages.jsonl.gz")).read_bytes()).splitlines()]
        output[host] = compare_pair(files, events, earlier)
        for change in ("missing", "duplicate", "image", "parent", "overrun"):
            bad = deepcopy(events)
            if change == "missing":
                bad.pop()
            elif change == "duplicate":
                bad.insert(0, bad[0])
            elif change == "image":
                bad[0]["image"] = "0" * 64
            elif change == "parent":
                bad[0]["spans"][0][1] = 0
            else:
                bad[0]["spans"][0][3][1] = bad[0]["end"][1] + 1
            try:
                compare_pair(files, bad, earlier)
            except (AssertionError, ValueError):
                continue
            raise ValueError("Accepted corrupt evidence: " + change)
    return output


if __name__ == "__main__":
    result = check(HERE)
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(result, indent=2))
    else:
        assert result == json.loads((HERE / "results.json").read_text())
        print("Checked both live pairs and rejected ten damaged trace copies.")
