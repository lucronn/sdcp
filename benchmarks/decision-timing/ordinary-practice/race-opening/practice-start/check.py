"""Replay launch timings through the first acknowledged input on the same host clock."""

import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median

from play import ORDER, SELECTED
from prepare import ORIGINAL, revised

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from records import BENCH, circuit, contents, first_call, read


def observed(folder, tag, launch, hashes):
    role = tag.split("-")[1]
    assert launch["notebook"] == SELECTED and launch["runner"] == hashes[role]
    assert launch["tag"] == tag
    if launch["exit"] != 0:
        return {"exit": launch["exit"]}
    path = folder / (tag + ".tar.xz")
    card, table = circuit(path, SELECTED, {"off_line"}, 6)
    game = card["games"]["off_line"]
    opening = first_call(path, SELECTED, folder / (launch["opening_image"] + ".jpg"))
    first, second = list(table["off_line"].values())[:2]
    s = launch["profile_clock"]
    assert launch["clock"] == s["implementation"]
    assert (
        first["gateway_clock"]["session"]
        == second["gateway_clock"]["session"]
        == s["session"]
        == opening["session"]
    )
    assert first["image_sha256"] == launch["opening_image"]
    start = launch["start_ns"]
    request = first["gateway_clock"]["request_start_ns"]
    returned = first["gateway_clock"]["reply_ns"]
    acknowledged = second["gateway_clock"]["request_start_ns"]
    assert start < request < returned <= acknowledged < launch["end_ns"]
    receipt = second["previous"]
    details = json.loads(contents(path)["gga_run_details.json"])["per_game_results"][0]
    load = details["render_stats"]["load_s"]
    ok = (
        opening["action"] == ["press_key", {"key": "Space"}]
        and receipt.get("ok") is True
        and receipt.get("tool") == "press_key"
        and receipt.get("error") is None
        and receipt.get("frame") == second["frame"]
        and first["frame"] <= receipt["received_frame"] <= second["frame"]
    )

    def ms(ns):
        return round(ns / 1e6, 3)

    return {
        "exit": 0,
        "session": s["session"],
        "seed": game["seed"],
        "picture": launch["opening_image"],
        "action_confirmed": ok,
        "following_frame": second["frame"],
        "launch_to_request_ms": ms(request - start),
        "first_reply_ms": ms(returned - request),
        "launch_to_ack_ms": ms(acknowledged - start) if ok else None,
        "launch_to_listener_ms": ms(launch["ready_unix_ns"] - launch["start_unix_ns"]),
        "organizer_load_ms": round(load * 1000, 1),
        "complete_game_ms": ms(launch["end_ns"] - start),
        "turns": game["turns"],
        "score": game["outcome"]["points"],
        "errors": opening["control_errors"],
    }


def warmup(folder, paired_runs):
    path = folder / "diagnostic.tar.xz"
    files = contents(path)
    trace = json.loads(files["browser-start-spans.json"])
    launch = read(folder / "diagnostic-launch.json")
    assert launch["exit"] == 0 and launch["notebook"] == SELECTED
    assert (
        launch["clock"] == trace["clock"] == launch["profile_clock"]["implementation"]
    )
    opening = first_call(path, SELECTED, folder / (launch["opening_image"] + ".jpg"))
    assert opening["session"] == launch["profile_clock"]["session"]
    assert opening["jpeg"] in {row["picture"] for row in paired_runs.values()}
    assert (
        opening["action"] == ["press_key", {"key": "Space"}]
        and opening["receipt"]["ok"]
    )
    spans = trace["spans"]
    assert all(span["ok"] and span["exit_ns"] >= span["enter_ns"] for span in spans)

    def unique(method):
        matches = [span for span in spans if span["method"] == method]
        assert len(matches) == 1
        return matches[0]

    def elapsed(span):
        return round((span["exit_ns"] - span["enter_ns"]) / 1e6, 3)

    start, browser_launch, load = map(unique, ("start", "_launch", "_load"))
    frames = [span for span in spans if span["method"] == "run_frames"]
    target = trace["configured_hold_frames"]
    assert target == trace["fps"] * trace["configured_hold_seconds"] == 300
    hold = next(span for span in frames if span["requested"] == target)
    assert hold["frame_after"] - hold["frame_before"] == target
    for outer, inner in ((start, browser_launch), (browser_launch, load), (load, hold)):
        assert (
            outer["enter_ns"]
            <= inner["enter_ns"]
            <= inner["exit_ns"]
            <= outer["exit_ns"]
        )
    rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()[:2]]
    ack = rows[1]["gateway_clock"]["request_start_ns"]
    assert (
        launch["start_ns"]
        <= start["enter_ns"]
        < start["exit_ns"]
        < rows[0]["gateway_clock"]["request_start_ns"]
        < ack
        < launch["end_ns"]
    )
    organizer_ms = (
        json.loads(files["gga_run_details.json"])["per_game_results"][0][
            "render_stats"
        ]["load_s"]
        * 1000
    )
    assert elapsed(start) <= organizer_ms + 50.01
    return {
        "session": opening["session"],
        "browser_source": trace["organizer_browser"],
        "configured_frames": target,
        "observed_frames": hold["frame_after"] - hold["frame_before"],
        "browser_start_ms": elapsed(start),
        "browser_launch_ms": elapsed(browser_launch),
        "load_page_ms": elapsed(load),
        "hold_ms": elapsed(hold),
        "organizer_load_ms": round(organizer_ms, 1),
        "launch_to_ack_ms": round((ack - launch["start_ns"]) / 1e6, 3),
        "turns": opening["turns"],
        "score": opening["score"],
    }


def host(folder):
    records = read(folder / "launches.json")
    original = (folder / "control-runner.txt").read_bytes()
    trial = (folder / "trial-runner.txt").read_bytes()
    assert trial == revised(original.decode()).encode()
    hashes = {
        role: sha256(source).hexdigest()
        for role, source in (("control", original), ("trial", trial))
    }
    assert hashes["control"] == ORIGINAL[folder.name]
    assert list(records) == [f"{i:02}-{r}" for i, p in enumerate(ORDER, 1) for r in p]
    raw = {tag: observed(folder, tag, r, hashes) for tag, r in records.items()}
    if any(row["exit"] or not row["action_confirmed"] for row in raw.values()):
        return {"passes": False, "runs": raw}
    assert len({row["session"] for row in raw.values()}) == len(raw)
    assert len({row["seed"] for row in raw.values()}) == 1
    pairs = []
    for i in range(1, len(ORDER) + 1):
        before, after = (raw[f"{i:02}-{r}"] for r in ("control", "trial"))
        pairs.append(
            {
                "pair": i,
                "same_picture": before["picture"] == after["picture"],
                "score_held": before["score"] <= after["score"],
                "faster": after["launch_to_ack_ms"] < before["launch_to_ack_ms"],
            }
        )
    medians = {}
    turns = {}
    for role in ("control", "trial"):
        rows = [row for tag, row in raw.items() if tag.endswith(role)]
        medians[role] = {
            k: round(median(row[k] for row in rows), 3)
            for k in (
                "launch_to_ack_ms",
                "launch_to_request_ms",
                "launch_to_listener_ms",
                "organizer_load_ms",
                "complete_game_ms",
                "first_reply_ms",
            )
        }
        turns[role] = sum(row["turns"] for row in rows)
    ratio = (
        medians["trial"]["launch_to_ack_ms"] / medians["control"]["launch_to_ack_ms"]
    )
    checks = {
        "median_10_percent": ratio <= 0.9,
        "at_least_three_faster": sum(p["faster"] for p in pairs) >= 3,
        "same_pictures": all(p["same_picture"] for p in pairs),
        "scores_held": all(p["score_held"] for p in pairs),
        "turns_held": turns["trial"] >= turns["control"],
        "clean_controls": all(row["errors"] == 0 for row in raw.values()),
    }
    return {
        "passes": all(checks.values()),
        "checks": checks,
        "medians_ms": medians,
        "percent_faster": round((1 - ratio) * 100, 2),
        "separate_browser_trace": warmup(folder, raw),
        "turns": turns,
        "pairs": pairs,
        "runs": raw,
    }


if __name__ == "__main__":
    hosts = {name: host(HERE / name) for name in ("mac", "linux")}
    receipts = {n: read(HERE / n / "installed.json") for n in hosts}
    assert receipts["mac"]["organizer"] == receipts["linux"]["organizer"]
    assert all(
        r["verified_assets"] == 62 and r["active_notebook"] == SELECTED
        for r in receipts.values()
    )
    for name, row in hosts.items():
        counts = []
        for file in ("control-suite.txt", "suite.txt"):
            suite = (HERE / name / file).read_text()
            tests = re.search(r"^Ran (\d+) tests in [\d.]+s\s+OK\s*\Z", suite, re.MULTILINE)
            assert tests
            counts.append(int(tests[1]))
        assert counts[0] == counts[1] and counts[0] >= {"mac": 361, "linux": 301}[name]
        row["trial_project_tests"] = counts[1]
        row["installed_runner"] = receipts[name]["installed_practice"]
        assert row["installed_runner"] == ORIGINAL[name]
        assert (
            row["separate_browser_trace"]["browser_source"]
            == receipts[name]["organizer"]["gga/browser.py"]
        )
    foundation = read(
        BENCH
        / "submission-output/public-roster/render-time/cave-worker/raster-threads/machine.json"
    )
    assert read(HERE / "phase-hashes.json") == {
        str(i): foundation["gates"][f"tests/verify_phase_{i}.sh"]["manifest"]
        for i in range(1, 7)
    }
    print(
        json.dumps(
            {
                "notebook": SELECTED,
                "timing_and_games_passed": all(v["passes"] for v in hosts.values()),
                "hosts": hosts,
            },
            indent=2,
        )
    )
