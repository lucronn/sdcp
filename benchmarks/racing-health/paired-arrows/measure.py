"""Reconstruct every pulse, its receipt, and its visible result from the four games."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from motion import Pictures
from probe import PULSES
from restart_probe import pulse

HERE = Path(__file__).resolve().parent
ROLES = ("direct", "reverse", "timed-direct", "timed-reverse")
CORNERS = ("Right+Up", "Left+Down", "Left+Up", "Right+Down")


def read(path):
    return json.loads(path.read_bytes())


def same(a, b, tolerance=2):
    return max(abs(x - y) for x, y in zip(a, b, strict=True)) <= tolerance


def plateau(points):
    if any(p is None for p in points):
        return None
    middle = [median(values) for values in zip(*points)]
    return middle if all(same(point, middle, 1) for point in points) else None


def steps(groups):
    return {
        "steps": [{"keys": keys, "duration_frames": 2} for keys in groups]
        + [{"keys": [], "duration_frames": 0}]
    }


def outcome(pictures, start, mode):
    # Two quiet frames after the last key has visibly taken effect plus one for confirmation.
    stop = start + {"single": 9, "together": 9, "scheduled": 11, "split": 13}[mode]
    if stop > max(pictures.frames):
        return {"status": "end of recording"}
    window = [pictures.at(f) for f in range(start - 2, stop + 1)]
    if any(scene == "menu" for scene, _ in window):
        return {"status": "menu in measurement window"}
    points = [p for _, p in window]
    origin = plateau(points[:3])
    end = plateau(points[-3:])
    if origin is None or end is None:
        return {"status": "car obscured or unstable at endpoint"}
    result = {
        "start": origin,
        "end": end,
        "delta": [b - a for a, b in zip(origin, end)],
    }
    if any(v <= 8 or v >= 248 for point in (origin, end) for v in point):
        return {**result, "status": "playfield boundary"}
    if any(point is None for point in points[2:]):
        return {**result, "status": "car obscured during motion"}
    # First picture at the final position that stays there for the rest of the window.
    elapsed = next(
        i
        for i in range(stop - start + 1)
        if all(same(p, end, 1.5) for p in points[i + 2 :])
    )
    return {
        **result,
        "status": "readable",
        "elapsed_frames": elapsed,
        "elapsed_ms": elapsed * 50,
    }


def measure(root, role, identities):
    turns = list(map(json.loads, (root / "turns.jsonl").read_bytes().splitlines()))
    packets = read(root / "pictures.json")
    practice = read(root / "practice.json")
    original = read(root / "gga_run_details.json")["per_game_results"][0]
    timed, reverse = role.startswith("timed"), role.endswith("reverse")
    seconds = 90 if timed else 20
    assert original["status"] == "ok" and original["game_id"] == "off_line"
    assert (
        practice["practice_date"] == "2026-07-23"
        and practice["notebook_sha256"] == identities[role]
    )
    assert original["seed"] == practice["seed"] == 3987577535
    assert practice["wall_capped_s"] is None and practice["game_s"] == seconds
    assert len(turns) == len(packets) == original["steps"] == seconds * 5 - 1
    cadence = original["cadence_stats"]
    assert cadence["replies"] == len(turns) and original["action_errors"] == 0
    assert all(
        cadence[key] == 0
        for key in ("refused", "dropped", "replaced", "reloads", "relaunches")
    )
    by_frame = {r["frame"]: r for r in turns}
    held = {p["frame"]: p["held"]["keys"] for p in packets}
    assert list(by_frame) == list(range(4, seconds * 20, 4))
    assert packets[0]["info"]["game_id"] == "off_line"
    for i, (r, p) in enumerate(zip(turns, packets, strict=True)):
        f = r["frame"]
        assert p["frame"] == f and p["recent"][-1][1] == p["image"] == r["image_sha256"]
        assert [round(t * 20) for t, _ in p["recent"]] == list(range(f - 3, f + 1))
        assert r["grid_frames"] == 4 and r["fps"] == 20
        if i:
            ack = r["previous"]
            assert ack["ok"] and ack["tool"] == turns[i - 1]["tool"]
            assert f - 4 < ack["received_frame"] <= ack["run_frame"] <= f
    pictures = Pictures(root, packets)
    for key in set(pictures.frames.values()):
        assert (
            sha256((root / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
        )
    attempts = []
    consumed = set()
    for row in turns:
        f = row["frame"]
        if row["tool"] != "sequence" or f in consumed:
            continue
        i = len(attempts)
        if timed:
            mode, keys = pulse(i, reverse)
            orientation = CORNERS[i % 4] if mode != "single" else keys[0][5:]
            assert i == 0 or f - attempts[-1]["frame"] >= 16
        else:
            pair = PULSES[i % 8]
            keys = ["Arrow" + k for k in (pair[::-1] if reverse else pair)]
            mode = "single" if len(pair) == 1 else "together"
            orientation = "+".join(pair)
            assert f == 16 + 12 * i
        groups = [keys]
        if mode == "scheduled":
            groups = [[k] for k in keys]
        elif mode == "split":
            groups = [[keys[0]]]
        assert row["params"] == steps(groups)
        requests = [f]
        if (
            mode == "split"
            and f + 4 in by_frame
            and by_frame[f + 4]["tool"] == "sequence"
        ):
            assert by_frame[f + 4]["params"] == steps([[keys[1]]])
            requests.append(f + 4)
            consumed.add(f + 4)
        receipts = [
            by_frame[t + 4]["previous"]["run_frame"] if t + 4 in by_frame else None
            for t in requests
        ]
        measured = outcome(pictures, f, mode)
        if None in receipts:
            measured = {"status": "end before receipt"}
        elif mode == "split" and len(requests) != 2:
            assert f + 4 not in by_frame or by_frame[f + 4]["tool"] == "press_key"
            measured = {"status": "second reply interrupted"}
        attempts.append(
            dict(
                frame=f,
                mode=mode,
                orientation=orientation,
                keys=keys,
                request_frames=requests,
                receipt_frames=receipts,
                held_at_next_observation=[held.get(t + 4) for t in requests],
                **measured,
            )
        )
    if not timed:
        assert len(attempts) == 24
    return dict(
        seconds=seconds,
        replies=len(turns),
        pictures=len(pictures.frames),
        space_requests=sum(r["tool"] == "press_key" for r in turns),
        attempts=attempts,
    )


def describe(game):
    attempts = game["attempts"]
    stats = {}
    for mode, orientation in sorted({(p["mode"], p["orientation"]) for p in attempts}):
        sample = [
            p for p in attempts if (p["mode"], p["orientation"]) == (mode, orientation)
        ]
        clean = [p for p in sample if p["status"] == "readable"]
        stats.setdefault(mode, {})[orientation] = dict(
            attempted=len(sample),
            readable=len(clean),
            median_delta=[median(v) for v in zip(*(p["delta"] for p in clean))]
            if clean
            else None,
            median_ms=median(p["elapsed_ms"] for p in clean) if clean else None,
        )
    return dict(
        replies=game["replies"],
        pictures=game["pictures"],
        space_requests=game["space_requests"],
        attempts=len(attempts),
        status=dict(Counter(p["status"] for p in attempts)),
        groups=stats,
    )


def compare(game, stats):
    result = {}
    for corner in CORNERS:
        h, v = corner.split("+")
        single = stats["groups"]["single"]
        if any(single[key]["readable"] < 2 for key in (h, v)):
            result[corner] = {"status": "insufficient single-axis controls"}
            continue
        target = [single[h]["median_delta"][0], single[v]["median_delta"][1]]
        row = {"single_axis_target": target}
        for mode in ("together", "scheduled", "split"):
            samples = [
                p
                for p in game["attempts"]
                if (p["orientation"], p["mode"], p["status"])
                == (corner, mode, "readable")
            ]
            times = [p["elapsed_ms"] for p in samples if same(p["delta"], target)]
            vertical = sum(same(p["delta"], [0, target[1]]) for p in samples)
            horizontal = sum(same(p["delta"], [target[0], 0]) for p in samples)
            row[mode] = dict(
                readable=len(samples),
                match_both_axes=len(times),
                match_vertical_only=vertical,
                match_horizontal_only=horizontal,
                median_ms_to_target=median(times) if times else None,
            )
        scheduled, split = row["scheduled"], row["split"]
        enough = all(
            data["readable"] >= 2 and data["match_both_axes"] == data["readable"]
            for data in (scheduled, split)
        )
        row["replicated_timing_gain_ms"] = (
            split["median_ms_to_target"] - scheduled["median_ms_to_target"]
            if enough
            else None
        )
        result[corner] = row
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--runs", type=Path, help="Use unpacked organizer recordings")
    args = cli.parse_args()
    identities = read(HERE / "identity.json")
    games = {}
    for role in ROLES:
        if args.runs:
            games[role] = measure(args.runs / role, role, identities)
            continue
        archive = HERE / role / "game.tar.gz"
        assert (
            sha256(archive.read_bytes()).hexdigest()
            == read(HERE / role / "gateway.json")["archive_sha256"]
        )
        with TemporaryDirectory() as folder, tarfile.open(archive) as tar:
            tar.extractall(folder, filter="data")
            games[role] = measure(Path(folder), role, identities)
    summary = {role: describe(game) for role, game in games.items()}
    for role in ROLES[2:]:
        summary[role]["comparison"] = compare(games[role], summary[role])
    for name, content in (("attempts", games), ("summary", summary)):
        file = HERE / (name + ".json")
        if args.check:
            assert read(file) == content, name
        else:
            file.write_text(json.dumps(content, indent=2) + "\n")
    for role, s in summary.items():
        print(role, s["replies"], "replies;", s["status"])


if __name__ == "__main__":
    main()
