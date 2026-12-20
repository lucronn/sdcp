"""Join the raw game evidence, request-builder intervals and offline replays."""

import gzip
from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
import tarfile

import polars as pl

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[4]
reply_intervals = run_path(
    str(BENCH / "decision-timing/notebook-cpu/practice_timing.py")
)["reply_intervals"]


def files(path):
    with tarfile.open(path) as source:
        return {m.name: source.extractfile(m).read() for m in source if m.isfile()}


def lines(data):
    return [json.loads(v) for v in data.splitlines()]


def ms(n):
    return round(n / 1000000, 3)


def distribution(values):
    ordered = sorted(values)
    return dict(
        median=ms(median(ordered)),
        p95=ms(ordered[ceil(0.95 * len(ordered)) - 1]),
        maximum=ms(ordered[-1]),
    )


def historical():
    original = files(HERE.parent / "profiled.tar.xz")
    turns = lines(original["turns.jsonl"])
    clocks = lines(original["decision-timings.jsonl"])
    rows = {
        t["frame"]: (t, c)
        for t, c in zip(turns, clocks, strict=True)
        if t["frame"] == c["frame"]
    }
    assert len(rows) == len(turns) == 2971
    pair = {}
    for frame in (6684, 6688):
        t, c = rows[frame]
        assert (
            t["gateway_clock"]["request_ready_ns"]
            - t["gateway_clock"]["request_start_ns"]
            == c["intervals"]["prepare_ns"]
        )
        assert (
            t["gateway_clock"]["preparation_cpu_ns"]
            == c["intervals"]["preparation_cpu_ns"]
        )
        assert t["image_sha256"] == sha256(original["timed-6688.jpg"]).hexdigest()
        assert t["image_bytes"] == len(original["timed-6688.jpg"])
        assert t["tool"] == "press_key" and t["params"] == {"key": "ArrowLeft"}
        pair[str(frame)] = dict(
            jpeg=t["image_sha256"],
            picture_bytes=t["image_bytes"],
            action=[t["tool"], t["params"]],
            prepare_ms=ms(c["intervals"]["prepare_ns"]),
            cpu_ms=ms(c["intervals"]["preparation_cpu_ns"]),
            round_trip_ms=t["relay_ms"],
        )
    assert max(rows, key=lambda k: rows[k][1]["intervals"]["prepare_ns"]) == 6688
    assert list(rows)[list(rows).index(6684) + 1] == 6688
    return dict(
        pair=pair,
        turns=len(turns),
        identical_adjacent_pictures=sum(
            a["image_sha256"] == b["image_sha256"] for a, b in zip(turns, turns[1:])
        ),
        preparation_ms=distribution([c["intervals"]["prepare_ns"] for c in clocks]),
    )


def check(host, old, ids):
    src = files(HERE / (host + ".tar.gz"))

    def data(name):
        return json.loads(src[name])

    capture, replay, episode = (
        data("capture.json"),
        data("replay.json"),
        data("game/practice.json"),
    )
    origin = data("game/notebook/listening.json")
    assert (
        origin["notebook_sha256"]
        == capture["notebook"]
        == episode["notebook_sha256"]
        == ids["candidate"]
    )
    assert episode["source_sha256"] == ids["candidate_agent"]
    assert (
        capture["start_ns"] < capture["end_ns"]
        and capture["host"] == replay["host"] == host
    )
    assert (
        capture["builder"] == replay["builder"]
        and episode["practice_request_builder"] == "reuse-tool-catalog"
    )
    assert (
        episode["practice_date"] == capture["date"] == "2026-07-23"
        and episode["game"] == "blarglike"
    )
    nsec = {"mac": 360, "linux": 60}[host]
    assert episode["game_s"] == nsec == capture["minutes"] * 60
    (official,) = data("game/gga_run_details.json")["per_game_results"]
    assert (
        official["game_id"] == "blarglike"
        and official["status"] == "ok"
        and official["seed"] == episode["seed"]
    )
    assert pl.read_parquet(BytesIO(src["game/submission.parquet"])).to_dicts() == [
        episode["gateway_row"]
    ]
    turns = lines(src["game/turns.jsonl"])
    clocks = lines(src["game/decision-timings.jsonl"])
    events = lines(src["game/notebook/agent-timings.jsonl"])
    profile = json.loads(gzip.decompress(src["builder.json.gz"]))
    stamps = profile["rows"]
    assert (
        len(turns) == len(stamps) == official["steps"] == episode["steps"]
        and profile["host"] == host
    )
    assert all(a["frame"] < b["frame"] for a, b in zip(turns, turns[1:]))
    expected = set(range(4, nsec * 20, 4))
    frames = [r["frame"] for r in turns]
    assert set(frames) <= expected and episode["decision_grid"][
        "observed_points"
    ] == len(frames)
    values = {}
    for turn, clock, event, r in zip(turns, clocks, events, stamps, strict=True):
        frame = r["frame"]
        assert (
            frame == turn["frame"] == clock["frame"] == event["frame"]
            and turn["seconds"] == clock["seconds"] == frame / 20
        )
        assert event["ok"] == (not bool(turn.get("agent_error"))) and all(
            clock[k] == v for k, v in event.items()
        )
        intervals = reply_intervals(turn, event, origin["profile_clock"]["session"])
        assert clock["intervals"] == intervals
        assert len(r["strips"]) == 2 and {s[0] for s in r["strips"]} == {
            "frames",
            "history",
        }
        marks = [
            r["start"],
            r["picture_start"],
            *(stamp for _, a, b in r["strips"] for stamp in (a, b)),
            r["picture_end"],
            r["end"],
        ]
        for i in range(3):
            assert all(a[i] <= b[i] for a, b in zip(marks, marks[1:]))
        gw = turn["gateway_clock"]
        assert (
            gw["request_start_ns"]
            <= r["start"][0]
            <= r["end"][0]
            <= gw["request_ready_ns"]
        )
        spans = {
            "build": [b - a for a, b in zip(r["start"], r["end"])],
            "catalog_and_dispatch": [
                b - a for a, b in zip(r["start"], r["picture_start"])
            ],
        }
        for name, a, b in r["strips"]:
            spans[name] = [y - x for x, y in zip(a, b)]
        spans["other_builder"] = [
            spans["build"][i]
            - sum(spans[k][i] for k in ("frames", "history", "catalog_and_dispatch"))
            for i in range(3)
        ]
        assert min(spans["other_builder"]) >= 0
        counts = dict(
            zip(
                profile["resource_fields"],
                [b - a for a, b in zip(r["usage_before"], r["usage_after"])],
            )
        )
        assert min(counts.values()) >= 0
        overlap = sum(
            max(0, min(b[0], r["end"][0]) - max(a[0], r["start"][0]))
            for _, a, b in profile["gc"]
        )
        values[frame] = dict(spans=spans, counts=counts, gc=overlap)
    labels = capture["labels"]
    peak = max(frames, key=lambda f: values[f]["spans"]["build"][0])
    assert labels["slowest"] == peak
    preceding = frames.index(peak)
    assert labels.get("preceding") == (frames[preceding - 1] if preceding else None)
    assert all((str(f) in labels) == (f in frames) for f in (6684, 6688))
    samples = {}
    with tarfile.open(fileobj=BytesIO(src["requests.tar.gz"])) as archive:
        assert sorted(archive.getnames()) == sorted(
            str(n) + ".pb" for n in set(labels.values())
        )
        for f in sorted(set(labels.values())):
            payload = archive.extractfile(str(f) + ".pb").read()
            sample = capture["samples"][str(f)]
            replayed = replay["frames"][str(f)]
            assert (
                sha256(payload).hexdigest()
                == sample["sha256"]
                == replayed["wire_sha256"]
            )
            assert (
                len(payload) == sample["bytes"] == replayed["bytes"]
                and replay["passes"]
                == len(replayed["wall_ns"])
                == len(replayed["cpu_ns"])
                == 21
            )
            ix = frames.index(f)
            t, c = turns[ix], clocks[ix]
            assert (
                t["image_sha256"] == sample["image"]
                and t["image_bytes"] == sample["picture_bytes"]
            )
            following = turns[ix + 1] if ix + 1 < len(frames) else None
            assert set(sample["fields"]) == set(replayed["field_sha256"])
            samples[str(f)] = dict(
                wire_bytes=len(payload),
                wire_sha256=sample["sha256"],
                picture_bytes=t["image_bytes"],
                jpeg=t["image_sha256"],
                strip_bytes=sample["strip_bytes"],
                strip_counts=replayed["frames"],
                action=[t["tool"], t["params"]],
                next_frame=following["frame"] if following else None,
                next_ack=following["previous"] if following else None,
                round_trip_ms=t["relay_ms"],
                gateway_prepare_ms=ms(c["intervals"]["prepare_ns"]),
                spans_ms={
                    k: dict(zip(("wall", "thread_cpu", "process_cpu"), map(ms, times)))
                    for k, times in values[f]["spans"].items()
                },
                process_resource_deltas=values[f]["counts"],
                gateway_gc_overlap_ms=ms(values[f]["gc"]),
                replay_wall_ms=distribution(replayed["wall_ns"]),
                replay_cpu_ms=distribution(replayed["cpu_ns"]),
            )
    changed = {}
    for label_a, label_b in (("preceding", "slowest"), ("6684", "6688")):
        if label_a in labels and label_b in labels:
            a, b = (str(labels[n]) for n in (label_a, label_b))
            fa, fb = (replay["frames"][n]["field_sha256"] for n in (a, b))
            changed[label_a + "_" + label_b] = [
                k for k in sorted(fa.keys() | fb.keys()) if fa.get(k) != fb.get(k)
            ]
    matches = {}
    for f, first in old["pair"].items():
        if f in samples:
            matches[f] = dict(
                same_picture=samples[f]["jpeg"] == first["jpeg"],
                same_action=samples[f]["action"] == first["action"],
            )
    peak_reading = episode.get("displayed_peak") or {}
    if peak_reading:
        assert data("game/best.json") == peak_reading
        best_turn = turns[frames.index(peak_reading["frame"])]
        assert sha256(src["game/best.jpg"]).hexdigest() == best_turn["image_sha256"]
        assert all(
            best_turn["hud"][k] == peak_reading[k]
            for k in ("floor", "battery", "nutrients", "score")
        )
    score = episode.get("practice_score", {"value": peak_reading.get("score")})
    if score.get("picture"):
        pic = score["picture"]
        assert sha256(src["game/" + pic["image"]]).hexdigest() == pic["sha256"]
        assert pic["score"] == pic["floor"] * pic["nutrients"] == score["value"]
    return dict(
        scheduled=len(expected),
        delivered=len(turns),
        missing_frames=sorted(expected - set(frames)),
        agent_errors=episode["agent_errors"],
        dropped=episode["dropped"],
        refused=episode["refused"],
        pictured_score=score["value"],
        floor=(score.get("picture") or peak_reading).get("floor"),
        build_wall_ms=distribution([v["spans"]["build"][0] for v in values.values()]),
        build_cpu_ms=distribution([v["spans"]["build"][1] for v in values.values()]),
        labels=labels,
        samples=samples,
        changed_observation_fields=changed,
        historical_matches=matches,
    )


if __name__ == "__main__":
    ids = json.loads((HERE.parents[1] / "identity.json").read_bytes())
    old = historical()
    print(
        json.dumps(
            dict(
                historical=old, hosts={h: check(h, old, ids) for h in ("mac", "linux")}
            ),
            indent=2,
        )
    )
