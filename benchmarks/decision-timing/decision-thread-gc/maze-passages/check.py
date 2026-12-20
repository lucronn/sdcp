"""Reconcile the four live games, September pairs and the seven frozen CPU pairs."""

import gzip
import json
import re
import runpy
import sys
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import polars as pl
from PIL import Image

from build import PARENT
from replay import fingerprint

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path[:0] = [str(HERE.parent / "source"), str(BENCH / "maze-exits")]
from maze_pixels import counters
from practice_gc_report import characterize, indexed, interval_totals, key

auditor = runpy.run_path(str(BENCH / "pictured-toggle-puzzle/check_practice.py"))[
    "check"
]
compare = runpy.run_path(str(BENCH / "pictured-toggle-puzzle/compare_practice.py"))[
    "compare"
]
health = runpy.run_path(str(BENCH / "submission-output/submission_output.py"))[
    "participant_health"
]
ROLES = ("parent", "candidate")


def read(path):
    return json.loads(path.read_bytes())


def packed(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def lines(data):
    return list(map(json.loads, data.splitlines()))


def july(folder, ids, role):
    expected = {
        "candidate": ids[role],
        "candidate_agent": ids["parent_agent" if role == "parent" else "agent"],
    }
    with TemporaryDirectory() as name:
        identity = Path(name) / "identity.json"
        identity.write_text(json.dumps(expected))
        result = auditor(folder, identity)["games"]
    assert health(folder / "server.log")["clean"]
    events = indexed(
        lines(gzip.decompress((folder / "decision-gc.jsonl.gz").read_bytes()))
    )
    clocks = packed(folder / "clocks.json.gz")
    circuit = packed(folder / "circuit.json.gz")
    total, wall, frame512 = 0, 0, None
    pauses = []
    for game in circuit["order"]:
        for turn, timing in zip(
            circuit["games"][game]["turns"], clocks[game], strict=True
        ):
            event = events.pop(key(timing["agent_clock"]))
            elapsed, cpu = interval_totals(event, timing)
            if game == "blarglike":
                total += cpu
                wall += elapsed
                if elapsed:
                    pauses.append([turn["frame"], elapsed, cpu])
                if turn["frame"] == 512:
                    frame512 = dict(
                        picture=turn["image_sha256"],
                        tool=turn["tool"],
                        **characterize(timing, event),
                    )
    assert not events
    return dict(
        games=result["games"],
        delivered=result["delivered"],
        clean=result["clean"],
        collection_cpu_ns=total,
        collection_wall_ns=wall,
        frame512=frame512,
        pauses=pauses,
    )


def september(host, role, ids):
    with tarfile.open(HERE / f"{host}-sep-{role}.tar.gz") as archive:
        data = {member.name: archive.extractfile(member).read() for member in archive}
    proof = json.loads(data.pop("manifest.json"))
    assert proof["files"] == {k: sha256(v).hexdigest() for k, v in data.items()}
    assert proof["exit"] == dict(case=f"{host}-sep-{role}", exit=0)
    book = (PARENT if role == "parent" else HERE / "candidate.ipynb").read_bytes()
    assert sha256(book).hexdigest() == ids[role] == proof["notebook"]
    modules = {}
    for cell in json.loads(book)["cells"]:
        text = "".join(cell["source"])
        if text.startswith("%%writefile "):
            header, body = text.split("\n", 1)
            modules[header.removeprefix("%%writefile ")] = sha256(
                body.encode()
            ).hexdigest()
    assert modules == proof["modules"]
    receipt = json.loads(data["practice.json"])
    assert receipt["source_sha256"] == modules["agent.py"]
    listener = json.loads(data["notebook/listening.json"])
    assert receipt["notebook_sha256"] == listener["notebook_sha256"] == ids[role]
    assert (
        receipt["practice_date"] == "2026-09-16"
        and receipt["practice_request_builder"] == "reuse-tool-catalog"
    )
    (gateway,) = json.loads(data["gga_run_details.json"])["per_game_results"]
    (submission,) = pl.read_parquet(BytesIO(data["submission.parquet"])).to_dicts()
    assert receipt["gateway_row"] == submission
    assert receipt["game"] == gateway["game_id"] == submission["game_id"] == "blarglike"
    assert (
        receipt["game_s"] == gateway["render_stats"]["game_s"] == 30
        and receipt["minutes"] == 0.5
    )
    assert receipt["seed"] == gateway["seed"]
    turns = lines(data["turns.jsonl"])
    clocks = lines(data["decision-timings.jsonl"])
    events = indexed(lines(data["notebook/decision-gc.jsonl"]))
    assert (
        len(turns)
        == receipt["steps"]
        == gateway["steps"]
        == gateway["cadence_stats"]["replies"]
    )
    ordered = []
    for turn, timing in zip(turns, clocks, strict=True):
        frame = turn["frame"]
        assert (
            frame == timing["frame"]
            and turn["seconds"] == timing["seconds"] == frame / 20
        )
        assert (
            turn["gateway_clock"]["session"]
            == timing["agent_clock"]["session"]
            == listener["profile_clock"]["session"]
        )
        interval_totals(events.pop(key(timing["agent_clock"])), timing)
        assert len(bytes.fromhex(turn["image_sha256"])) == 32
        ordered.append([frame, turn["image_sha256"], turn["tool"], turn["params"]])
    assert not events
    frames = [r[0] for r in ordered]
    assert frames == sorted(set(frames)) and set(frames) <= set(range(4, 600, 4))
    pictured = json.loads(data["best.json"])
    assert pictured == receipt["displayed_peak"]
    assert sha256(data["best.jpg"]).hexdigest() == next(
        r[1] for r in ordered if r[0] == pictured["frame"]
    )
    with Image.open(BytesIO(data["best.jpg"])) as im:
        hud = counters(im.convert("RGB"))
    assert all(pictured[k] == v for k, v in hud.items())
    assert (
        hud["floor"] * hud["nutrients"]
        == hud["score"]
        == max(t["hud"]["score"] for t in turns if t.get("hud"))
    )
    with TemporaryDirectory() as name:
        log = Path(name) / "server.log"
        log.write_bytes(data["notebook/server.log"])
        healthy = health(log)["clean"]
    failures = [receipt[k] for k in ("refused", "dropped", "agent_errors")]
    failures += [gateway[k] for k in ("action_errors", "dropped")]
    failures += [
        gateway["cadence_stats"][k] for k in ("refused", "dropped", "replaced")
    ]
    clean = (
        healthy
        and all(row["ok"] for row in clocks)
        and not any(failures)
        and gateway["status"] == "ok"
        and receipt["wall_capped_s"] is None
    )
    return dict(
        seed=receipt["seed"],
        actions=fingerprint(ordered),
        delivered=len(ordered),
        clean=clean,
        score=hud["score"],
    ), ordered


def paired(host, ids, actions):
    raw = read(HERE / f"{host}-pairs.json")
    assert raw["host"] == host and len(raw["pairs"]) == 7
    assert raw["harness_sha256"] == {
        name: sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("replay.py", "paired.py", "queries.json")
    }
    source = dict(parent=ids["parent_agent"], candidate=ids["agent"])
    isolated, whole = ({role: [] for role in ROLES} for _ in range(2))
    for i, pair in enumerate(raw["pairs"]):
        assert pair["order"] == list(ROLES if i % 2 == 0 else reversed(ROLES))
        assert list(pair["measurements"]) == pair["order"]
        for role, timings in pair["measurements"].items():
            a, b = timings["isolated"], timings["whole"]
            assert (
                a["source"] == b["source"] == source[role] and b["actions"] == actions
            )
            assert len(b["times_ns"]) == 128 and all(t > 0 for t in b["times_ns"])
            assert sum(b["times_ns"]) == b["cpu_ns"] and a["cpu_ns"] > 0
            isolated[role].append(a["cpu_ns"])
            whole[role].append(b["cpu_ns"])
    verify = raw["verify"]
    for role in ROLES:
        assert raw["memory"][role]["source"] == verify[role]["source"] == source[role]
        assert verify[role]["cells"] == [600] * 3
        expected_rows = [600, 600, 600] if role == "parent" else [31, 31, 58]
        assert verify[role]["materialized"] == expected_rows
    for field in ("extra_score_counts", "extra_score_digests"):
        assert verify["parent"][field] == verify["candidate"][field]
    own = [sum(verify[r]["materialized"]) for r in ROLES]
    heap = [raw["memory"][r]["retained_bytes"] for r in ROLES]
    small, full = ([median(values[r]) for r in ROLES] for values in (isolated, whole))
    assert own[0] == 1800 and all(n > 0 for n in heap + small + full)
    return (
        dict(
            rows=own,
            materialized_by_room=verify["candidate"]["materialized"],
            retained_bytes=heap,
            isolated_cpu_ns=small,
            whole_cpu_ns=full,
            extra_float_comparisons=sum(verify["parent"]["extra_score_counts"]),
        ),
        dict(
            row_limit=own[1] <= own[0] * 0.1,
            retained=heap[1] <= heap[0] * 0.5,
            isolated_cpu=small[1] <= small[0] * 0.85,
            whole_cpu=full[1] <= full[0] * 1.05,
        ),
    )


def qualify():
    ids, queries, builds = (
        read(HERE / name) for name in ("identity.json", "queries.json", "builds.json")
    )
    assert builds["host_notebooks"] == dict(
        mac=ids["candidate"], linux=ids["candidate"]
    )
    original = packed(HERE.parent / "linux/circuit.json.gz")["games"]["blarglike"][
        "turns"
    ][:128]
    digest = fingerprint(
        [[r["frame"], r["image_sha256"], r["tool"], r["params"]] for r in original]
    )
    assert digest == queries["actions"] and queries["source"] == ids["parent_agent"]
    assert [i for i in original if i["frame"] == 512]
    hosts, criteria = {}, {}
    for host in ("mac", "linux"):
        folder, new = HERE.parent / host, HERE / (host + "-july")
        assert read(folder / "runtime.json") == read(new / "runtime.json")
        assert read(HERE / (host + "-july-exit.json")) == dict(
            case=host + "-july", exit=0
        )
        old_july, new_july = july(folder, ids, "parent"), july(new, ids, "candidate")
        matches = compare(folder, new)["games"]
        game_outcomes = {
            name: [g["value"], new_july["games"][name]["value"]]
            for name, g in old_july["games"].items()
        }
        sep = {role: september(host, role, ids) for role in ROLES}
        before, after = [dict((r[0], r[1:]) for r in sep[role][1]) for role in ROLES]
        common = set(before) & set(after)
        same_pictures = sum(before[f][0] == after[f][0] for f in common)
        same_controls = sum(before[f][1:] == after[f][1:] for f in common)
        run = [sep[role][0] for role in ROLES]
        assert run[0]["seed"] == run[1]["seed"]
        timings, checks = paired(host, ids, digest)
        log = (HERE / (host + "-suite.txt")).read_text().strip()
        (count,) = re.findall(r"^Ran (\d+) tests? in ", log, re.MULTILINE)
        assert log.endswith("\nOK") and int(count) >= 390
        checks.update(
            july_complete=all(
                s["clean"] and s["delivered"] == 596 for s in (old_july, new_july)
            ),
            july_outcomes=all(b >= a for a, b in game_outcomes.values()),
            maze_collection=bool(
                all(
                    s["games"]["blarglike"]["delivered"] == 149
                    for s in (old_july, new_july)
                )
                and new_july["collection_cpu_ns"] < old_july["collection_cpu_ns"]
            ),
            september_complete=all(s["clean"] and s["delivered"] == 149 for s in run),
            september_match=same_pictures == same_controls == 149
            and run[0]["score"] == run[1]["score"],
        )
        hosts[host] = dict(
            tests=int(count),
            timings=timings,
            all_game_turns=[s["delivered"] for s in (old_july, new_july)],
            july_outcomes=game_outcomes,
            matched_july=matches,
            collection_cpu_ns=[s["collection_cpu_ns"] for s in (old_july, new_july)],
            collection_peaks=[
                max(s["pauses"], key=lambda row: row[1], default=None)
                for s in (old_july, new_july)
            ],
            frame512=[s["frame512"] for s in (old_july, new_july)],
            september=run,
            september_same_pictures=same_pictures,
            september_same_controls=same_controls,
        )
        criteria.update({host + "_" + k: v for k, v in checks.items()})
    return dict(
        parent=ids["parent"],
        candidate=ids["candidate"],
        criteria=criteria,
        hosts=hosts,
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2))
