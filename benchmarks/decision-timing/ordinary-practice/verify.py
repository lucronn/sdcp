"""Reconcile organizer receipts, the two ordinary clocks, and independent same-turn timestamps."""

import gzip
import json
import re
import subprocess
import sys
from hashlib import sha256
from io import StringIO
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
TIMING = HERE.parent
BENCH = TIMING.parent
sys.path[:0] = [
    str(TIMING / "decision-grid"),
    str(TIMING / "rpc-boundaries"),
    str(BENCH / "submission-output"),
]
import itertools

from join_trace import join
from practice_grid import decision_grid
from practice_timing import following_gap, reconcile_calls
from submission_output import classify

EARLIER = BENCH / "cave-three-nine/selection"
GAMES = {"off_line", "blarglike", "cavebots", "asteroid_capitalist"}
PARTS = ("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(rows):
    return "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)


def compare_turns(first, second):
    left, right = ({r["frame"]: r for r in rows} for rows in (first, second))
    frames = sorted(left.keys() & right.keys())
    return {
        "first": len(first),
        "second": len(second),
        "shared": len(frames),
        "same_picture": sum(
            left[f]["image_sha256"] == right[f]["image_sha256"] for f in frames
        ),
        "same_move": sum(
            (left[f]["tool"], left[f]["params"])
            == (right[f]["tool"], right[f]["params"])
            for f in frames
        ),
    }


def independent(raw, episode, turns, ticks, start):
    trace = raw["independent"]
    clocks = trace["clocks"]
    assert clocks["notebook"]["pid"] == raw["ready"]["pid"]
    assert (
        clocks["gateway"]["implementation"]
        == raw["ready"]["profile_clock"]["implementation"]
    )
    stop = start + len(turns)
    gateway, notebook = (trace[k][start:stop] for k in ("gateway", "notebook"))
    joined = join(
        {
            "clocks": clocks,
            "receipt": episode,
            "turns": turns,
            "agent": ticks,
            "gateway": gateway,
            "notebook": notebook,
        }
    )
    assert joined["decisions"] == len(turns)
    overhead = []
    for turn, tick, g, n in zip(turns, ticks, gateway, notebook, strict=True):
        a, b = turn["gateway_clock"], tick["agent_clock"]
        # The independent gateway and notebook wrappers each sit inside the ordinary timers.
        assert (
            a["request_start_ns"]
            <= g["request_start"][0]
            <= g["request_done"][0]
            <= a["request_ready_ns"]
        )
        assert (
            a["request_ready_ns"]
            <= g["predict_start"][0]
            <= g["client_send"][0]
            <= n["server_enter"][0]
        )
        assert n["observation_done"][0] <= b["start_ns"] <= n["agent_start"][0]
        assert n["agent_done"][0] <= b["end_ns"] <= n["server_return"][0]
        assert (
            n["server_return"][0]
            <= g["client_return"][0]
            <= g["predict_done"][0]
            <= a["reply_ns"]
        )
        overhead.append(
            tick["intervals"]["elapsed_ns"]
            - (g["predict_done"][0] - g["request_start"][0])
        )
    return {
        "turns": len(turns),
        "inner_missing": joined["missing"],
        "slowest": max(joined["rows"], key=lambda row: row["total_ms"]),
        "before_gaps": [row for row in joined["rows"] if row["missing_after"]],
        "matched_cave_turns": [
            row
            for row in joined["rows"]
            if episode["game"] == "cavebots" and row["frame"] in (256, 308)
        ],
        "median_outer_margin_ms": round(median(overhead) / 1e6, 3),
        "max_outer_margin_ms": round(max(overhead) / 1e6, 3),
    }


def clocks(turns, events, saved, receipt, session):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "turns.jsonl").write_text(encoded(turns))
        result = reconcile_calls(
            StringIO(encoded(events)), folder, expected_session=session
        )
        assert result == receipt
        replay = [
            json.loads(line)
            for line in (folder / result["file"]).read_text().splitlines()
        ]
        assert replay == saved
    if session is None:
        assert not any("intervals" in t or "following_gap" in t for t in saved)
        return None
    late = []
    for index, (turn, tick) in enumerate(zip(turns, saved, strict=True)):
        interval = tick["intervals"]
        assert sum(interval[k] for k in PARTS) == interval["elapsed_ns"]
        assert all(interval[k] >= 0 for k in PARTS)
        assert abs(round(turn["relay_ms"] * 1e6) - interval["elapsed_ns"]) <= 500
        assert interval["agent_ns"] == tick["agent_wall_ns"]
        if "following_gap" in tick:
            gap = tick["following_gap"]
            assert gap["receipt"] == turns[index + 1].get("previous")
            late.append(
                {
                    "frame": tick["frame"],
                    "gap": gap,
                    "picture": turn["image_sha256"],
                    "tool": turn["tool"],
                    "params": turn["params"],
                    "intervals_ms": milliseconds(interval),
                }
            )
    worst = max(saved, key=lambda t: t["intervals"]["elapsed_ns"])
    current = next(row for row in turns if row["frame"] == worst["frame"])
    return {
        "paired": len(saved),
        "median_ms": {
            k: round(median(t["intervals"][k] for t in saved) / 1e6, 3)
            for k in (*PARTS, "elapsed_ns")
        },
        "slowest": {
            "frame": worst["frame"],
            "picture": current["image_sha256"],
            "tool": current["tool"],
            "ms": milliseconds(worst["intervals"]),
        },
        "gaps": late,
    }


def milliseconds(intervals):
    return {
        key.removesuffix("_ns"): round(value / 1e6, 3)
        for key, value in intervals.items()
    }


def game_arm(name, ids):
    host = name.split("-")[0]
    raw = read(HERE / "games" / (name + ".json.gz"))
    ready = raw["ready"]
    assert (
        raw["served_agent"] == ids["participant"]
        and ready["notebook_sha256"] == ids["notebook"]
    )
    historical = name in ("mac-before", "mac-legacy-client")
    unprofiled = name == "mac-unprofiled"
    staged = name in ("mac-revised", "mac-witness", "linux-minute")
    version = "previous" if name == "mac-before" else ("next" if staged else "release")
    assert raw["runner"] == ids["hosts"][host][version]
    if name == "mac-legacy-client":
        assert (
            raw["original_parent"]
            == ids["hosts"][host]["previous"]["practice_notebook.py"]
        )
    assert ("agent" in raw) == (not unprofiled)
    assert ("profile_clock" in ready) == (not unprofiled and not historical)
    session = ready.get("profile_clock", {}).get("session")
    if session:
        assert re.fullmatch("[0-9a-f]{32}", session)
    audited = classify(
        pl.read_parquet(HERE / "games" / (name + ".parquet")).to_dicts(), raw["gateway"]
    )
    assert all(row["episode_status"] == "ok" for row in audited["rows"])
    gateway = {row["game_id"]: row for row in raw["gateway"]["per_game_results"]}
    expected = GAMES if name == "linux-witness" else {"cavebots"}
    assert set(gateway) == set(raw["games"]) == expected
    episodes = raw["practice"].get("episodes", [raw["practice"]])
    assert len(episodes) == len(expected) and {e["game"] for e in episodes} == expected
    output = {}
    offset = 0
    for ep in episodes:
        game = ep["game"]
        assert (
            ep["notebook_sha256"] == ids["notebook"]
            and ep["source_sha256"] == ids["participant"]
        )
        assert ep["wall_capped_s"] is None and ep["practice_date"] == "2026-03-11"
        assert ep["practice_request_builder"] == "reuse-tool-catalog"
        ledger = raw["games"][game]
        turns = ledger["turns"]
        assert ep["steps"] == gateway[game]["steps"] == len(turns)
        assert ep["decision_grid"] == decision_grid(turns)
        for frame, identity in ledger["opening"].items():
            picture = HERE / "pictures" / (identity + ".jpg")
            assert (
                digest(picture)
                == identity
                == next(r["image_sha256"] for r in turns if r["frame"] == int(frame))
            )
            with Image.open(picture) as photo:
                photo.verify()
        assert ledger["opening"]
        grid, fps = turns[0]["grid_frames"], turns[0]["fps"]
        assert all(x["grid_frames"] == grid and x["fps"] == fps for x in turns)
        scheduled = set(range(grid, round(ep["game_s"] * fps), grid))
        frames = [row["frame"] for row in turns]
        assert frames == sorted(set(frames)) and set(frames) <= scheduled
        missing = sorted(scheduled - set(frames))
        bounded = [f for f in missing if frames[0] < f < frames[-1]]
        assert len(bounded) == ep["decision_grid"]["unobserved_points"]
        entry = {
            "seed": ep["seed"],
            "game_s": ep["game_s"],
            "turns": len(turns),
            "expected": len(scheduled),
            "missing": missing,
            "errors": ep["agent_errors"] + ep["refused"] + ep["dropped"],
        }
        assert (
            entry["errors"]
            == gateway[game]["action_errors"]
            + gateway[game]["cadence_stats"]["refused"]
            + gateway[game]["dropped"]
        )
        if unprofiled:
            assert "joined" not in ledger and "decision_timing" not in ep
            assert not any("gateway_clock" in row for row in turns)
        else:
            ticks = ledger["joined"]
            events = raw["agent"][offset : offset + len(turns)]
            summary = clocks(turns, events, ticks, ep["decision_timing"], session)
            if summary:
                assert sum(g["gap"]["count"] for g in summary["gaps"]) == len(bounded)
                entry["clocks"] = summary
            if "independent" in raw:
                entry["independent"] = independent(raw, ep, turns, ticks, offset)
                assert entry["independent"]["inner_missing"] == missing
        offset += len(turns)
        output[game] = entry
    if not unprofiled:
        assert offset == len(raw["agent"])
    if "independent" in raw:
        assert (
            offset
            == len(raw["independent"]["notebook"])
            == len(raw["independent"]["gateway"])
        )
        for side, first, last in (
            ("gateway", "request_start", "predict_done"),
            ("notebook", "server_enter", "server_return"),
        ):
            stamps = raw["independent"][side]
            assert all(a[last][0] < b[first][0] for a, b in itertools.pairwise(stamps))
    return output, raw["games"]


def old_rows(arm):
    return [
        json.loads(line)
        for line in gzip.decompress(
            (EARLIER / "games" / arm / "cavebots/turns.jsonl.gz").read_bytes()
        ).splitlines()
    ]


def previous_gap():
    old = old_rows("linux-circuit")
    (index,) = [i for i, turn in enumerate(old) if turn["frame"] == 308]
    a, b = old[index : index + 2]
    gap = following_gap(a, b)
    assert (
        gap["first"] == gap["last"] == 312
        and gap["receipt"] == b["previous"]
        and b["frame"] == 316
    )
    assert a["relay_ms"] == 185.384 and "gateway_clock" not in a
    return {
        "frame": 308,
        "relay_ms": a["relay_ms"],
        "bounded_gap": gap,
        "intervals_available": False,
    }


def rebuild(ids):
    for host, versions in ids["hosts"].items():
        with TemporaryDirectory() as tmp:
            runner = Path(tmp) / "practice_notebook.py"
            runner.write_bytes(
                gzip.decompress(
                    (HERE / "baseline" / (host + "-runner.py.gz")).read_bytes()
                )
            )
            assert digest(runner) == versions["previous"][runner.name]
            assert (
                digest(TIMING / "practice_timing.py")
                == versions["previous"]["practice_timing.py"]
            )
            subprocess.run(
                [
                    "git",
                    "apply",
                    "--whitespace=error",
                    str(HERE / (host + "-runner.patch")),
                ],
                cwd=tmp,
                check=True,
            )
            assert digest(runner) == versions["release"][runner.name]
            subprocess.run(
                [
                    "git",
                    "apply",
                    "-R",
                    "--whitespace=error",
                    str(HERE / "child-protocol.patch"),
                ],
                cwd=tmp,
                check=True,
            )
            assert digest(runner) == versions["next"][runner.name]
    assert digest(HERE / "test_reply_clocks.py") == ids["test_sha256"]


def same_cave_turn(arms):
    older = next(r for r in old_rows("linux-circuit") if r["frame"] == 308)
    summaries = {}
    for arm in ("linux-minute", "linux-witness", "linux-installed"):
        if arm not in arms:
            continue
        cave = arms[arm]["cavebots"]
        rows = {t["frame"]: t for t in cave["turns"]}
        if 308 not in rows:
            summaries[arm] = {"observed": False}
            continue
        row = rows[308]
        entry = next(t for t in cave["joined"] if t["frame"] == 308)
        summaries[arm] = {
            "observed": True,
            "same_picture": row["image_sha256"] == older["image_sha256"],
            "same_move": (row["tool"], row["params"])
            == (older["tool"], older["params"]),
            "ms": milliseconds(entry["intervals"]),
        }
    return summaries


def slow_control(arms, games):
    slow = games["linux-minute"]["cavebots"]["clocks"]["slowest"]
    frame = slow["frame"]

    def summarize(turns, ticks):
        for i, (turn, tick) in enumerate(zip(turns, ticks, strict=True)):
            if turn["frame"] != frame:
                continue
            return {
                "same_picture": turn["image_sha256"] == slow["picture"],
                "tool": turn["tool"],
                "params": turn["params"],
                "relay_ms": turn["relay_ms"],
                "agent_ms": round(tick["agent_wall_ns"] / 1e6, 3),
                "next_receipt": turns[i + 1]["previous"]
                if i + 1 < len(turns)
                else None,
            }
        return None

    result = {}
    for arm in ("linux-minute", "linux-witness", "linux-installed"):
        if arm in arms:
            trace = arms[arm]["cavebots"]
            result[arm] = summarize(trace["turns"], trace["joined"])
    for arm in ("linux-candidate", "linux-circuit", "linux-repeat"):
        old_ticks = (
            EARLIER / "games" / arm / "cavebots/decision-timings.jsonl.gz"
        ).read_bytes()
        result["earlier-" + arm] = summarize(
            old_rows(arm),
            [json.loads(s) for s in gzip.decompress(old_ticks).splitlines()],
        )
    return {"frame": frame, "picture": slow["picture"], "comparisons": result}


def report(*, installed=True):
    ids = read(HERE / "identity.json")
    rebuild(ids)
    assert digest(HERE / "child-protocol.patch") == ids["child_protocol_patch"]
    assert all(
        digest(HERE / (host + "-runner.patch")) == spec["patch"]
        for host, spec in ids["hosts"].items()
    )
    assert all(
        digest(HERE / "practice_timing.py") == host["next"]["practice_timing.py"]
        for host in ids["hosts"].values()
    )
    assert ids["notebook"] == read(EARLIER / "identity.json")["candidate"]
    arms = [
        "mac-before",
        "mac-revised",
        "mac-witness",
        "mac-release-witness",
        "mac-legacy-client",
        "linux-minute",
        "linux-witness",
    ]
    if installed:
        arms += ["mac-installed", "linux-installed", "mac-unprofiled"]
    data, raw = {}, {}
    for arm in arms:
        data[arm], raw[arm] = game_arm(arm, ids)
    before = read(EARLIER / "games/linux-candidate/practice.json")
    assert before["notebook_sha256"] == ids["notebook"]
    assert data["linux-minute"]["cavebots"]["seed"] == before["seed"]
    assert (
        data["mac-before"]["cavebots"]["seed"]
        == data["mac-revised"]["cavebots"]["seed"]
    )
    pairs = {
        "mac": compare_turns(
            raw["mac-before"]["cavebots"]["turns"],
            raw["mac-revised"]["cavebots"]["turns"],
        ),
        "linux": compare_turns(
            old_rows("linux-candidate"), raw["linux-minute"]["cavebots"]["turns"]
        ),
    }
    suites = {}
    for host in ("mac", "linux"):
        log = (HERE / (host + "-suite.log")).read_text()
        assert log.rstrip().endswith("OK")
        suites[host] = int(re.search(r"^Ran (\d+) tests ", log, re.MULTILINE)[1])
    linux = [g for arm in ("linux-minute", "linux-witness") for g in data[arm].values()]
    race = raw["linux-witness"]["off_line"]
    missed = next(
        t for t in race["joined"] if t.get("following_gap", {}).get("first") == 96
    )
    index = next(
        i for i, t in enumerate(race["turns"]) if t["frame"] == missed["frame"]
    )
    turn = race["turns"][index]
    assert (
        turn["frame"] == 92
        and turn["tool"] == "skip"
        and race["turns"][index + 1]["frame"] == 100
    )
    race_matches = {}
    for arm in ("linux-circuit", "linux-repeat"):
        folder = EARLIER / "games" / arm / "off_line"
        old = [
            json.loads(s)
            for s in gzip.decompress(
                (folder / "turns.jsonl.gz").read_bytes()
            ).splitlines()
        ]
        j = next(i for i, t in enumerate(old) if t["frame"] == turn["frame"])
        assert (old[j]["image_sha256"], old[j]["tool"], old[j]["params"]) == (
            turn["image_sha256"],
            turn["tool"],
            turn["params"],
        )
        assert old[j + 1]["frame"] == 96
        race_matches[arm] = {
            "relay_ms": old[j]["relay_ms"],
            "following_frame": old[j + 1]["frame"],
        }
    assert sum(g["expected"] for g in linux) == 895 and all(
        g["errors"] == 0 for a in data.values() for g in a.values()
    )
    result = {
        "notebook": ids["notebook"],
        "suites": suites,
        "pairs": pairs,
        "linux_qualification": {
            "received": sum(g["turns"] for g in linux),
            "scheduled": 895,
        },
        "earlier_gap": previous_gap(),
        "slow_control": slow_control(raw, data),
        "same_race_turn": {
            "frame": turn["frame"],
            "picture": turn["image_sha256"],
            "controls": race_matches,
        },
        "same_frame_308": same_cave_turn(raw),
        "games": data,
    }
    if installed:
        proof = sha256(
            (json.dumps(report(installed=False), indent=2) + "\n").encode()
        ).hexdigest()
        installs = read(HERE / "installations.json")
        assert set(installs) == set(ids["hosts"])
        for host, receipt in installs.items():
            previous = read(EARLIER / "registries.json")[host]["after"]
            assert receipt["notebook_target"] == previous["target"]
            assert receipt["editable_participant"] == previous["editable"]["agent.py"]
            assert (
                receipt["host"] == host
                and receipt["notebook"] == ids["notebook"]
                and receipt["check"] is False
            )
            assert receipt["installation_entry"] == "practice_notebook.py"
            assert receipt["qualification_sha256"] == proof
            assert receipt["installed"] == {
                **ids["hosts"][host]["release"],
                "tests/test_reply_clocks.py": ids["test_sha256"],
            }
            checks = (HERE / (host + "-installed-suite.log")).read_text()
            assert (
                checks.rstrip().endswith("OK")
                and int(re.search(r"^Ran (\d+) tests ", checks, re.MULTILINE)[1])
                == suites[host]
            )
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualification", action="store_true")
    args = parser.parse_args()
    print(json.dumps(report(installed=not args.qualification), indent=2))
