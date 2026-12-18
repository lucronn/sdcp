"""Reconcile delivered games against the decision frame at which each public reply took effect."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from practice_grid import decision_grid, gap_evidence

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent.parent
EARLIER = BENCH / "maze-start-and-stairs"


def load(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def gaps(turns):
    result = decision_grid(turns)
    counted = {key: 0 for key in ("already_rendered", "wall_clock_only", "unresolved")}
    items = []
    for a, b in zip(turns, turns[1:]):
        cadence = a["grid_frames"]
        missing = list(range(a["frame"] + cadence, b["frame"], cadence))
        if not missing:
            continue
        v = gap_evidence(a, b, cadence)
        r = b["previous"]
        assert r["ok"] and r["frame"] == b["frame"] and r["tool"] == a["tool"]
        assert not any(r.get(k) for k in ("dropped", "replaced", "notice", "error"))
        assert a["frame"] <= r["run_frame"] <= r["received_frame"] < b["frame"]
        assert r["frame"] == cadence * (r["received_frame"] // cadence + 1)
        for name, value in [
            ("already_rendered", sum(k <= r["run_frame"] for k in missing)),
            (
                "wall_clock_only",
                sum(r["run_frame"] < k <= r["received_frame"] for k in missing),
            ),
            ("unresolved", sum(k > r["received_frame"] for k in missing)),
        ]:
            assert value == v[name]
            counted[name] += value
        if r["received_frame"] > r["run_frame"]:
            # Enumerate integer handouts independently. The printed latency represents a half-ms interval.
            rate = a["fps"]
            elapsed = r["wall_latency_s"]
            c = r["received_frame"]
            handouts = [
                h
                for h in range(a["frame"], r["run_frame"] + 1)
                if (c - h) / rate <= elapsed + 0.0005 + 1e-12
                and (c - h + 1) / rate > elapsed - 0.0005 - 1e-12
            ]
            assert handouts and v["handout_frame_range"] == [handouts[0], handouts[-1]]
        items.append(
            dict(
                **v,
                missing_frames=missing,
                relay_ms=a["relay_ms"],
                agent_wall_ms=round(a["agent_wall_ns"] / 1e6, 3),
            )
        )
    assert (
        sum(counted.values()) == result["unobserved_points"]
        and counted == result["missed_points"]
    )
    return dict(missed_points=counted, gaps=items)


def old_games(foundation):
    earlier = {}
    for host in ("mac", "linux"):
        p = EARLIER / "games" / (host + "-installed.json.gz")
        assert sha256(p.read_bytes()).hexdigest() == foundation["historical_" + host]
        rows = [dict(t, fps=20) for t in load(p)["turns"]]
        assert all(
            t["seconds"] == t["frame"] / 20 and t["grid_frames"] == 4 for t in rows
        )
        earlier[host] = gaps(rows)
    return earlier


def circuits():
    sources = {
        "stairs": "maze-stair-arrivals/circuits/linux-staged.json.gz",
        "filter": "maze-exact-reuse/linux-circuit.json.gz",
    }
    result = {}
    for name, rel in sources.items():
        p = BENCH / rel
        report = {}
        for game, episode in load(p)["games"].items():
            rows = []
            for t in episode["turns"]:
                assert t["seconds"] == t["frame"] / 20 and t["frame"] % 4 == 0
                rows.append(
                    dict(
                        t,
                        tool=t["action"][0],
                        fps=20,
                        grid_frames=4,
                        agent_wall_ns=t.get("agent_wall_ns", t.get("wall_ns")),
                    )
                )
            report[game] = gaps(rows)
        result[name] = dict(
            source=rel, sha256=sha256(p.read_bytes()).hexdigest(), games=report
        )
    return result


def game(host, mode, foundation):
    p = HERE / "games" / f"{host}-{mode}.json.gz"
    data = load(p)
    r = data["receipt"]
    turns = data["turns"]
    assert r["notebook_sha256"] == foundation["notebook"] and r["game"] == "blarglike"
    assert (
        r["game_s"] == 48
        and r["practice_date"] == "2026-03-11"
        and r["steps"] == len(turns)
    )
    assert not (r["agent_errors"] or r["refused"] or r["dropped"] or r["wall_capped_s"])
    assert r["builder"] == ("stock" if mode == "stock" else "reuse-tool-catalog")
    frames = [t["frame"] for t in turns]
    assert frames == sorted(set(frames))
    assert all(
        0 < t["frame"] < 960
        and t["frame"] % 4 == 0
        and t["fps"] == 20
        and t["grid_frames"] == 4
        and t["seconds"] == t["frame"] / 20
        for t in turns
    )
    assert r["decision_grid"] == decision_grid(turns)
    peak = r["peak_picture"]
    assert max((t["hud"] or {}).get("score", 0) for t in turns) == peak["score"]
    seen = next(t for t in turns if t["frame"] == peak["frame"])
    assert (
        seen["image_sha256"] == peak["sha256"] and seen["hud"]["score"] == peak["score"]
    )
    report = dict(
        turns=len(turns),
        scheduled=239,
        missing=sorted(set(range(4, 960, 4)) - set(frames)),
        first_frame=frames[0],
        last_frame=frames[-1],
        peak=peak["score"],
        median_relay_ms=round(median(t["relay_ms"] for t in turns), 3),
        median_agent_ms=round(median(t["agent_wall_ns"] for t in turns) / 1e6, 3),
        **gaps(turns),
    )
    return data, report


def verify():
    f = json.loads((HERE / "foundation.json").read_bytes())
    installation = json.loads((HERE / "installation.json").read_bytes())
    hosts = {}
    for host in ("mac", "linux"):
        installed = installation[host]
        for field, name in (
            ("installed_helper", "practice_grid.py"),
            ("installed_test", "test_grid_receipts.py"),
            ("contract", "contract.json"),
            ("suite_log", host + "-suite.log"),
        ):
            assert installed[field] == sha256((HERE / name).read_bytes()).hexdigest()
        log = (HERE / (host + "-suite.log")).read_text()
        assert (
            log.strip().endswith("OK") and f"Ran {installed['tests']} tests in " in log
        )
        assert installed["selected_notebook"] == f["notebook"]
        stock, sr = game(host, "stock", f)
        reuse, rr = game(host, "reuse", f)
        assert all(
            stock["receipt"][k] == reuse["receipt"][k]
            for k in ("seed", "opening_layout", "source_sha256")
        )
        a, b = [{t["frame"]: t for t in d["turns"]} for d in (stock, reuse)]
        shared = sorted(a.keys() & b.keys())
        same = [k for k in shared if a[k]["image_sha256"] == b[k]["image_sha256"]]
        actions = [
            k
            for k in same
            if (a[k]["tool"], a[k]["params"]) == (b[k]["tool"], b[k]["params"])
        ]
        first = next((k for k in sorted(a.keys() | b.keys()) if k not in actions), None)
        matched_gaps = []
        for mode, run in (("stock", sr), ("reuse", rr)):
            for gap in run["gaps"]:
                k = gap["issued_frame"]
                if k in actions:
                    matched_gaps.append(
                        dict(
                            frame=k,
                            late_mode=mode,
                            picture=a[k]["image_sha256"],
                            action=[a[k]["tool"], a[k]["params"]],
                            stock_relay_ms=a[k]["relay_ms"],
                            reuse_relay_ms=b[k]["relay_ms"],
                            stock_agent_ms=round(a[k]["agent_wall_ns"] / 1e6, 3),
                            reuse_agent_ms=round(b[k]["agent_wall_ns"] / 1e6, 3),
                        )
                    )
        hosts[host] = dict(
            stock=sr,
            reuse=rr,
            shared_frames=len(shared),
            identical_pictures=len(same),
            identical_pictures_and_moves=len(actions),
            first_difference_or_gap=first,
            late_turns_with_matching_picture_and_move=matched_gaps,
        )
    return dict(historical=old_games(f), earlier_linux_circuits=circuits(), hosts=hosts)


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
