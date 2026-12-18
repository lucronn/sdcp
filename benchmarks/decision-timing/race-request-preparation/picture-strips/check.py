"""Reconcile serialized messages, thread clocks and decision slots from the original games."""

import gzip
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
import tarfile

HERE = Path(__file__).resolve().parent
GRID = HERE.parent.parent / "decision-grid"
sys.path.insert(0, str(GRID))
from practice_grid import decision_grid


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def percentile(values, fraction):
    return sorted(values)[ceil(fraction * len(values)) - 1]


def ms(nanoseconds):
    return round(nanoseconds / 1_000_000, 4)


def replay_checks():
    summaries = {}
    originals = {}
    for name in ("mac", "linux"):
        with tarfile.open(HERE.parent / (name + "-messages.tar.gz")) as archive:
            rows = []
            for member in sorted(
                archive.getmembers(), key=lambda m: int(Path(m.name).stem)
            ):
                raw = archive.extractfile(member).read()
                rows.append(
                    dict(
                        frame=int(Path(member.name).stem),
                        length=len(raw),
                        wire_sha256=sha256(raw).hexdigest(),
                    )
                )
            originals[name] = rows
    baseline = digest(HERE.parent / "builder.py")
    candidate = digest(HERE / "practice_tool_catalog.py")
    controls = None
    for host in ("mac", "linux"):
        r = read(HERE / (host + "-replay.json"))
        assert (
            r["inputs"] == originals
            and r["prior_sha256"] == baseline
            and r["candidate_sha256"] == candidate
        )
        assert r["concurrent"] == 48 and len(r["controls"]) == 15
        if controls is None:
            controls = r["controls"]
        assert r["controls"] == controls
        warm = {"old": [], "new": []}
        visits = set()
        for row in r["timing"]:
            k = (row["archive"], row["repeat"], row["builder"])
            assert k not in visits and 0 <= row["repeat"] < 9
            visits.add(k)
            t = row["thread_ns"]
            assert len(t) == len(originals[k[0]]) and all(
                type(v) is int and v > 0 for v in t
            )
            warm[k[2]].extend(t[1:])
        assert len(visits) == 2 * 2 * 9
        summaries[host] = {
            label: dict(
                warm_calls=len(v),
                median_cpu_ms=ms(median(v)),
                p95_cpu_ms=ms(percentile(v, 0.95)),
            )
            for label, v in warm.items()
        }
        summaries[host]["median_reduction_percent"] = round(
            100 * (1 - median(warm["new"]) / median(warm["old"])), 2
        )
        summaries[host]["passed"] = median(warm["new"]) <= 0.8 * median(
            warm["old"]
        ) and percentile(warm["new"], 0.95) <= percentile(warm["old"], 0.95)
    return summaries


def segments(row):
    c = row["clocks"]
    points = [c[k] for k in ("start", "prepared", "send", "returned", "end")]
    assert all(
        isinstance(v, list) and len(v) == 2 and all(type(n) is int for n in v)
        for v in points
    )
    assert all(b[0] >= a[0] and b[1] >= a[1] for a, b in zip(points, points[1:]))
    raw = points[-1][0] - points[0][0]
    assert raw <= row["relay_ms"] * 1_000_000 + 501
    assert 0 <= row["agent_wall_ns"] <= points[3][0] - points[2][0]
    return dict(
        prep=points[1][0] - points[0][0],
        prep_cpu=points[1][1] - points[0][1],
        rpc=points[3][0] - points[2][0],
        rpc_cpu=points[3][1] - points[2][1],
        other=points[2][0] - points[1][0] + points[4][0] - points[3][0],
        total=raw,
    )


def overlap(start, end, collections):
    return sum(
        max(0, min(end, stop[0]) - max(start, begin[0]))
        for _, begin, stop in collections
    )


def sample_costs(evidence):
    costs = {}
    for host in ("mac", "linux"):
        traces = read(HERE / (host + "-live-samples.json"))
        assert set(traces) == {Path(name).parent.name for name in evidence}
        comparisons = {}
        for game, run in traces.items():
            expected = {
                int(Path(name).stem): sample
                for name, sample in evidence.items()
                if Path(name).parent.name == game
            }
            samples = run["samples"]
            assert [s["frame"] for s in samples] == sorted(expected)
            for s in samples:
                original = expected[s["frame"]]
                assert (s["wire_bytes"], s["wire_sha256"]) == (
                    original["length"],
                    original["wire_sha256"],
                )
            times = run["cpu_ns"]
            assert len(times) == 9 and all(set(row) == {"old", "new"} for row in times)
            assert all(
                len(v) == len(samples) and all(type(n) is int and n > 0 for n in v)
                for row in times
                for v in row.values()
            )
            med = {
                key: median([n for row in times for n in row[key]])
                for key in ("old", "new")
            }
            comparisons[game] = dict(
                samples=len(samples),
                old_ms=ms(med["old"]),
                new_ms=ms(med["new"]),
                reduction_percent=round(100 * (1 - med["new"] / med["old"]), 2),
            )
        costs[host] = comparisons
    return costs


def focus(row, collections):
    v = segments(row)
    c = row["clocks"]
    assert v["prep"] + v["rpc"] + v["other"] == v["total"]
    return dict(
        frame=row["frame"],
        relay_ms=row["relay_ms"],
        prep_ms=ms(v["prep"]),
        prep_cpu_ms=ms(v["prep_cpu"]),
        rpc_ms=ms(v["rpc"]),
        rpc_gateway_cpu_ms=ms(v["rpc_cpu"]),
        agent_ms=ms(row["agent_wall_ns"]),
        agent_cpu_ms=ms(row["agent_cpu_ns"]),
        other_measured_ms=ms(v["other"]),
        gateway_gc_during_prep_ms=ms(
            overlap(c["start"][0], c["prepared"][0], collections)
        ),
        gateway_gc_during_rpc_ms=ms(
            overlap(c["send"][0], c["returned"][0], collections)
        ),
    )


def game_report(game, data, seconds, collections):
    ep, turns = data["receipt"], data["turns"]
    assert (
        ep["game"] == game
        and ep["game_s"] == seconds
        and ep["practice_date"] == "2026-03-11"
    )
    assert len(turns) == ep["steps"] and decision_grid(turns) == ep["decision_grid"]
    frames = [r["frame"] for r in turns]
    expected = set(range(4, seconds * 20, 4))
    assert frames == sorted(set(frames)) and set(frames) <= expected
    assert all(
        r["fps"] == 20 and r["grid_frames"] == 4 and r["seconds"] == r["frame"] / 20
        for r in turns
    )
    missing = sorted(expected - set(frames))
    outer = [i for i in missing if i < frames[0] or i > frames[-1]]
    breakdown = []
    for a, b in zip(turns, turns[1:]):
        lost = list(range(a["frame"] + 4, b["frame"], 4))
        if lost:
            ack = b["previous"]
            matched = (
                ack.get("frame") == b["frame"]
                and ack.get("ok") is True
                and ack.get("tool") == a["tool"]
                and not any(
                    ack.get(k) for k in ("error", "notice", "replaced", "dropped")
                )
                and type(ack.get("run_frame")) is int
                and type(ack.get("received_frame")) is int
                and a["frame"] <= ack["run_frame"] <= ack["received_frame"] < b["frame"]
            )
            rendered = sum(i <= ack["run_frame"] for i in lost) if matched else 0
            timed = (
                sum(ack["run_frame"] < i <= ack["received_frame"] for i in lost)
                if matched
                else 0
            )
            breakdown.append(
                dict(
                    **focus(a, collections),
                    missing=lost,
                    rendered=rendered,
                    wall_only=timed,
                    unresolved=len(lost) - rendered - timed,
                )
            )
    assert sum(len(g["missing"]) for g in breakdown) + len(outer) == len(missing)
    computed = dict(
        already_rendered=sum(g["rendered"] for g in breakdown),
        wall_clock_only=sum(g["wall_only"] for g in breakdown),
        unresolved=sum(g["unresolved"] for g in breakdown),
    )
    assert computed == ep["decision_grid"]["missed_points"]
    v = [segments(r) for r in turns]
    slow = max(range(len(v)), key=lambda i: v[i]["prep"])
    samples = data["samples"]
    for name, index in [("first", 0), ("last", -1), ("slowest", slow)]:
        witness = samples[name]
        assert (
            witness["frame"] == frames[index]
            and witness["image_sha256"] == turns[index]["image_sha256"]
        )
        assert (
            witness["length"]
            > witness["picture_bytes"]
            + witness["strip_bytes"]
            + witness["history_bytes"]
        )
    peak = max(turns, key=lambda r: r["relay_ms"])
    errors = dict(
        refused=ep["refused"],
        dropped=ep["dropped"],
        agent=ep["agent_errors"],
        failed_callbacks=sum(r["ok"] is not True for r in turns),
        wall_cap=ep["wall_capped_s"],
    )
    return dict(
        delivered=len(turns),
        scheduled=len(expected),
        errors=errors,
        missing=missing,
        bookends=outer,
        gaps=breakdown,
        passed=not missing and not any(errors.values()),
        median_prep_cpu_ms=ms(median([x["prep_cpu"] for x in v])),
        p95_prep_cpu_ms=ms(percentile([x["prep_cpu"] for x in v], 0.95)),
        median_relay_ms=round(median([r["relay_ms"] for r in turns]), 3),
        worst_prep=focus(turns[slow], collections),
        worst_relay=focus(peak, collections),
    )


def practice_outcomes(host, data_by_tag):
    outcomes = {}
    with tarfile.open(HERE / (host + "-practice.tar.gz")) as archive:
        for member in archive.getmembers():
            tag = Path(member.name).stem
            assert tag.startswith(host + "-") and tag not in outcomes
            data = data_by_tag[tag]
            raw = archive.extractfile(member).read()
            assert sha256(raw).hexdigest() == data["sources"]["practice.json"]
            summary = json.loads(raw)
            episodes = summary.get("episodes", [summary])
            game_results = {}
            for ep in episodes:
                game = ep["game"]
                assert all(
                    ep[k] == v for k, v in data["games"][game]["receipt"].items()
                )
                if game == "off_line":
                    value, unit = (
                        ep["racing"]["best_visible"],
                        "best visible racing points",
                    )
                elif game == "blarglike":
                    peak = ep["displayed_peak"]
                    assert peak["score"] == peak["nutrients"] * peak["floor"]
                    assert peak["frame"] in {
                        r["frame"] for r in data["games"][game]["turns"]
                    }
                    value, unit = peak["score"], "peak maze points"
                elif game == "cavebots":
                    value = ep["cave_survival"]["best_battle_hud_interval"][
                        "duration_s"
                    ]
                    unit = "seconds of continuously observed battle"
                else:
                    assert game == "asteroid_capitalist"
                    value, unit = (
                        ep["flight_earnings"]["confirmed_dollars"],
                        "confirmed dollars",
                    )
                game_results[game] = dict(value=value, unit=unit)
            assert set(game_results) == set(data["games"])
            outcomes[tag] = game_results
    assert set(outcomes) == {
        name for name in data_by_tag if name.startswith(host + "-")
    }
    return outcomes


def installed_checks(runners, notebook, circuit):
    result = {}
    for host in ("mac", "linux"):
        record = read(HERE / (host + "-installation.json"))
        receipt = record["receipt"]
        turns = record["turns"]
        frames = [row["frame"] for row in turns]
        suite = HERE / (host + "-suite.log")
        assert digest(suite) == record["suite_sha256"]
        assert (
            f"Ran {record['tests']} tests in " in suite.read_text()
            and suite.read_text().strip().endswith("OK")
        )
        assert record["builder"] == digest(HERE / "practice_tool_catalog.py")
        assert record["entry_point"] == runners[host]["installed_runner"]
        assert receipt["notebook_sha256"] == notebook
        assert receipt["game"] == "blarglike" and receipt["game_s"] == 9
        assert receipt["practice_request_builder"] == "reuse-tool-catalog"
        assert len(frames) == receipt["steps"] and frames == sorted(set(frames))
        assert set(frames) <= set(range(4, 180, 4))
        assert all(row["seconds"] == row["frame"] / 20 for row in turns)
        assert decision_grid(turns) == receipt["decision_grid"]
        assert all(
            0 <= row["agent_wall_ns"] <= row["relay_ms"] * 1e6 + 501 for row in turns
        )
        result[host] = dict(
            tests=record["tests"],
            turns=len(turns),
            scheduled=44,
            missing=sorted(set(range(4, 180, 4)) - set(frames)),
            refused=receipt["refused"],
            dropped=receipt["dropped"],
            agent_errors=receipt["agent_errors"],
            wall_cap=receipt["wall_capped_s"],
        )
        if host == "linux":
            gap = receipt["decision_grid"]["gap_receipts"][0]
            issued = gap["issued_frame"]
            preceding = {row["frame"]: row for row in turns if row["frame"] <= issued}
            with tarfile.open(HERE / "linux-maze-opening.tar.gz") as archive:
                images = {
                    int(Path(m.name).stem): sha256(
                        archive.extractfile(m).read()
                    ).hexdigest()
                    for m in archive.getmembers()
                }
            assert images == {k: v["image_sha256"] for k, v in preceding.items()}
            slow = preceding[issued]
            earlier = next(
                r
                for r in circuit["games"]["blarglike"]["turns"]
                if r["frame"] == issued
            )
            for k in ("tool", "params", "image_sha256"):
                assert earlier[k] == slow[k]
            result[host]["matched_picture"] = dict(
                frame=issued,
                observed_opening=len(images),
                image_sha256=slow["image_sha256"],
                relay_ms=slow["relay_ms"],
                agent_ms=ms(slow["agent_wall_ns"]),
                agent_cpu_ms=ms(slow["agent_cpu_ns"]),
                circuit_agent_ms=ms(earlier["agent_wall_ns"]),
                circuit_cpu_ms=ms(earlier["agent_cpu_ns"]),
            )
    return result


def check():
    replay = replay_checks()
    installation = read(GRID / "installation.json")
    foundation = read(GRID / "foundation.json")
    runs = {}
    circuits = {"off_line", "blarglike", "asteroid_capitalist", "cavebots"}
    data_by_tag = {}
    for tag, names, seconds in [
        ("mac-new", {"asteroid_capitalist"}, 30),
        ("mac-old", {"asteroid_capitalist"}, 30),
        ("linux-old", circuits, 30),
        ("linux-new", circuits, 30),
        ("linux-minute", {"cavebots"}, 60),
    ]:
        d = json.loads(gzip.decompress((HERE / (tag + ".json.gz")).read_bytes()))
        host = tag.split("-")[0]
        assert (
            d["notebook"] == foundation["notebook"]
            and d["runner"] == installation[host]["installed_runner"]
        )
        assert d["builder"] == digest(
            HERE.parent / "builder.py"
            if tag.endswith("old")
            else HERE / "practice_tool_catalog.py"
        )
        assert (
            set(d["games"]) == names and {r["game_id"] for r in d["parquet"]} == names
        )
        assert all(
            ep["receipt"]["gateway_row"] in d["parquet"] for ep in d["games"].values()
        )
        assert all(
            n in (0, 1, 2) and a[0] <= b[0] and a[1] <= b[1]
            for n, a, b in d["collections"]
        )
        runs[tag] = {
            game: game_report(game, ep, seconds, d["collections"])
            for game, ep in d["games"].items()
        }
        data_by_tag[tag] = d
    assert len({d["agent"] for d in data_by_tag.values()}) == 1
    matched = {}
    for host in ("mac", "linux"):
        matched[host] = {}
        for game, current in data_by_tag[host + "-new"]["games"].items():
            before = data_by_tag[host + "-old"]["games"][game]
            a, b = [{r["frame"]: r for r in d["turns"]} for d in (before, current)]
            shared = sorted(set(a) & set(b))
            pictures = [
                i for i in shared if a[i]["image_sha256"] == b[i]["image_sha256"]
            ]
            moves = [
                i
                for i in pictures
                if (a[i]["tool"], a[i]["params"]) == (b[i]["tool"], b[i]["params"])
            ]
            matched[host][game] = dict(
                shared_frames=len(shared),
                identical_pictures=len(pictures),
                identical_moves_on_those=len(moves),
            )
            missed_after = {
                gap["frame"]
                for mode in ("old", "new")
                for gap in runs[host + "-" + mode][game]["gaps"]
            }
            matched[host][game]["before_a_gap"] = [
                dict(
                    image_sha256=a[i]["image_sha256"],
                    tool=a[i]["tool"],
                    params=a[i]["params"],
                    previous=focus(a[i], data_by_tag[host + "-old"]["collections"]),
                    direct=focus(b[i], data_by_tag[host + "-new"]["collections"]),
                )
                for i in sorted(missed_after & set(moves))
            ]
    originals = data_by_tag["linux-new"]["games"]
    expected = {
        f"{name}/{s['frame']}.pb": s
        for name, game in originals.items()
        for s in game["samples"].values()
    }
    with tarfile.open(HERE / "linux-new.wires.tar.gz") as archive:
        actual = {}
        for member in archive.getmembers():
            assert member.name not in actual
            raw = archive.extractfile(member).read()
            actual[member.name] = (len(raw), sha256(raw).hexdigest())
    assert actual == {k: (s["length"], s["wire_sha256"]) for k, s in expected.items()}
    old = list(runs["linux-old"].values())
    new = list(runs["linux-new"].values())
    qualifying = new + list(runs["linux-minute"].values())
    delivered = sum(r["delivered"] for r in qualifying)
    qualified = all(r["passed"] for r in qualifying)
    eligible = (
        all(r["passed"] for r in replay.values())
        and all(
            not any(g["errors"].values()) for ep in runs.values() for g in ep.values()
        )
        and sum(r["delivered"] for r in new) >= sum(r["delivered"] for r in old)
    )
    return dict(
        replay=replay,
        runs=runs,
        practice_outcomes={
            **practice_outcomes("mac", data_by_tag),
            **practice_outcomes("linux", data_by_tag),
        },
        matched=matched,
        original_live_messages=len(expected),
        sample_cpu=sample_costs(expected),
        linux_qualification=dict(
            delivered=delivered,
            scheduled=sum(r["scheduled"] for r in qualifying),
            passed=qualified,
        ),
        eligible_to_install=eligible,
        installed=installed_checks(
            installation, foundation["notebook"], data_by_tag["linux-new"]
        ),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
