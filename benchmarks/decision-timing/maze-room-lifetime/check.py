"""Check the recorded decisions, memory samples, timings and four public games."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from capture import BOARDS, REFERENCE

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
REPO = BENCH.parent


def read(path):
    return json.loads(path.read_bytes())


def workload(board):
    raw = gzip.decompress((HERE / (board + ".json.gz")).read_bytes())
    data = json.loads(raw)
    folder = REPO / REFERENCE / "three-move-detour/fresh-boards"
    game = folder / (board + "-parent.tar.xz")
    assert sha256(game.read_bytes()).hexdigest() == data["archive_sha256"]
    assert (
        sha256((folder / "opening-required.tar.xz").read_bytes()).hexdigest()
        == data["opening_sha256"]
    )
    replay = data["replay"]
    turns = replay["matching_turns"]
    if replay["status"] == "matched":
        assert turns == 2000
    else:
        assert (
            board == "june-08"
            and replay["status"] == "different_action"
            and replay["frame"] == (turns + 1) * 4
        )
    with tarfile.open(game) as archive:
        controls = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
    digest = sha256()
    for index, row in enumerate(controls[:turns], 1):
        assert row["frame"] == 4 * index
        value = [row["frame"], row["image_sha256"], row["tool"], row["params"]]
        digest.update(
            json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        )
    assert digest.hexdigest() == replay["controls_sha256"]
    if replay["status"] == "different_action":
        row = controls[turns]
        assert [row["tool"], row["params"]] == replay["recorded"] != replay["replayed"]
    calls = data["calls"]
    layouts = [bytes.fromhex(v) for v in data["layouts"]]
    assert all(len(v) == 600 and set(v) <= {0, 1, 2} for v in layouts)
    assert len(set(layouts)) == len(layouts)
    assert all(
        4 <= r[1] <= turns * 4 and not r[1] % 4 and 0 <= r[2] < len(layouts)
        for r in calls
    )
    assert [r[1] for r in calls] == sorted(r[1] for r in calls)
    for event, frame, room, *_ in calls:
        if event == "board":
            observed = controls[frame // 4 - 1]
            cells = observed.get("maze_tiles") or (
                observed.get("maze_scene") or {}
            ).get("cells")
            assert cells and len(cells) == 600
            terrain = bytes(
                1 if cell == "#" else 2 if cell == ">" else 0 for cell in cells
            )
            assert terrain == layouts[room]
    by_kind = {
        kind: sum(r[0] == kind for r in calls) for kind in ("board", "walk", "score")
    }
    assert sum(by_kind.values()) == len(calls)
    return sha256(raw).hexdigest(), dict(
        turns=turns,
        first_difference=replay.get("frame"),
        distinct_layouts=len(layouts),
        queries=by_kind,
        control_digest=digest.hexdigest(),
    )


def ordinary(host, ids):
    check = runpy.run_path(str(BENCH / "pictured-toggle-puzzle/check_practice.py"))[
        "check"
    ]
    health = runpy.run_path(str(BENCH / "submission-output/submission_output.py"))[
        "participant_health"
    ]
    results = []
    assert read(HERE / (host + "-public-exit.json")) == dict(
        case=host + "-public", exit=0
    )
    for folder, role, agent in (
        (BENCH / "dinosaur-runner" / (host + "-public"), "parent", "parent_agent"),
        (HERE / (host + "-public"), "candidate", "agent"),
    ):
        with TemporaryDirectory() as tmp:
            proof = Path(tmp) / "identity.json"
            proof.write_text(
                json.dumps(dict(candidate=ids[role], candidate_agent=ids[agent]))
            )
            report = check(folder, proof)["games"]
        results.append((report, health(folder / "server.log")["clean"]))
    parent, trial = (s[0] for s in results)
    assert (
        set(parent["games"])
        == set(trial["games"])
        == {"off_line", "blarglike", "cavebots", "asteroid_capitalist"}
    )
    values = {
        g: [v["value"], trial["games"][g]["value"]] for g, v in parent["games"].items()
    }
    return dict(
        all_game_turns=[x[0]["delivered"] for x in results],
        outcomes=values,
        clean=all(
            r["clean"] and healthy and r["delivered"] == 596 for r, healthy in results
        ),
    )


def qualification():
    ids = read(HERE / "identity.json")
    hashes, games = {}, {}
    for board in BOARDS:
        hashes[board], games[board] = workload(board)
    criteria = {}
    hosts = {}
    for host in ("mac", "linux"):
        recorded = read(HERE / (host + "-pairs.json"))
        assert recorded["host"] == host and len(recorded["pairs"]) == 7
        for i, pair in enumerate(recorded["pairs"]):
            assert pair["order"] == (
                ["parent", "candidate"] if i % 2 == 0 else ["candidate", "parent"]
            )
            assert all(0 < x for x in pair["cpu_ns"].values())
        cpu = {
            role: median(pair["cpu_ns"][role] for pair in recorded["pairs"])
            for role in ("parent", "candidate")
        }
        apr = {}
        for role, src in (("parent", "parent_agent"), ("candidate", "agent")):
            data = recorded["roles"][role]
            assert data["agent"] == ids[src] and data["workloads"] == hashes
            assert (
                data["native"]
                and data["native"] == recorded["roles"]["parent"]["native"]
            )
            assert re.search(
                r"Ran 1 test in [\d.]+s\s+OK\s*\Z",
                (HERE / (host + "-" + role + "-small-rooms.txt")).read_text(),
            )
            for board in BOARDS:
                for mode, report in data["diagnostics"][board].items():
                    assert report["agent"] == ids[src] and report["rooms"] == len(
                        report["samples"]
                    )
                    assert (
                        report["active"] == min(8, report["rooms"])
                        and report["evictions"] == report["rooms"] - report["active"]
                    )
                    assert report["retired_after_collection"] == 0
                    assert (
                        report["hits"] + report["rooms"]
                        == games[board]["queries"]["board"]
                    )
                    assert all(
                        0 <= point[2] <= max(i + 1 - 8, 0)
                        for i, point in enumerate(report["samples"])
                    )
                    if role == "candidate":
                        assert (
                            not any(s[2] for s in report["samples"])
                            and report["retired_before_collection"] == 0
                        )
                assert (data["diagnostics"][board]["normal"]["samples"] or [[0, 0, 0]])[
                    -1
                ][1] == data["diagnostics"][board]["memory"]["active"]
            apr[role] = data["diagnostics"]["april-11"]["memory"]
        before, after = apr.values()
        assert [v[:2] for v in before["samples"]] == [v[:2] for v in after["samples"]]
        full_navigator = {}
        for role, agent in (("parent", "parent_agent"), ("candidate", "agent")):
            trace = read(HERE / f"{host}-game-{role}.json")
            assert (
                trace["agent"] == ids[agent]
                and trace["turns"] == games["april-11"]["turns"]
            )
            assert trace["control_digest"] == games["april-11"]["control_digest"]
            assert (
                trace["evictions"] == before["evictions"]
                and trace["retired_after_collection"] == 0
            )
            assert [v[:2] for v in trace["samples"]] == [
                v[:2] for v in before["samples"]
            ]
            full_navigator[role] = dict(
                at_end=trace["retired_at_end"],
                peak_at_room_entry=max(v[2] for v in trace["samples"]),
                collections=trace["collections_by_generation"],
            )
        tests = (HERE / (host + "-suite.txt")).read_text()
        count = int(re.search(r"Ran (\d+) tests in", tests).group(1))
        live = ordinary(host, ids)
        criteria.update(
            {
                host + "_lifetime": before["evictions"] >= 8
                and before["retired_before_collection"] == before["evictions"]
                and after["retired_before_collection"] == 0,
                host + "_retained_memory": after["retained_bytes"]
                <= 0.8 * before["retained_bytes"],
                host + "_cpu": cpu["candidate"] <= 1.10 * cpu["parent"],
                host + "_public_delivery": live["clean"],
                host + "_public_outcomes": all(
                    b >= a for a, b in live["outcomes"].values()
                ),
                host + "_tests": count == 394 and tests.strip().endswith("OK"),
            }
        )
        hosts[host] = dict(
            **live,
            tests=count,
            full_navigator=full_navigator,
            cpu_ns=cpu,
            retired_before_collection=[
                s["retired_before_collection"] for s in apr.values()
            ],
            retained_bytes=[s["retained_bytes"] for s in apr.values()],
            default_retired_at_end=[
                recorded["roles"][r]["diagnostics"]["april-11"]["normal"][
                    "retired_before_collection"
                ]
                for r in apr
            ],
        )
    return dict(
        candidate=ids["candidate"],
        games=games,
        criteria=criteria,
        hosts=hosts,
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    print(json.dumps(qualification(), indent=2))
