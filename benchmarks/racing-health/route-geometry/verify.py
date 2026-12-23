"""Replay both notebooks on the original new road and recalculate the reported timing gates."""

import argparse
from hashlib import sha256
from pathlib import Path
from statistics import median
import subprocess
import sys

from hosted import fetch, prepare, unpack_archive
from live import native
from replay import HERE, IDS, REG, ROLES, read, save, summarize
from scorecards import extract


def episode_times(report):
    timed = REG["timed"]
    assert set(report["roads"]) == set(timed + REG["replay"])
    sums = dict.fromkeys(ROLES, 0)
    rows = {}
    matched = hits = calls = 0
    route_ns = dict.fromkeys(ROLES, 0)
    for name, road in report["roads"].items():
        geo = road["geometry"]
        assert all(geo[r]["matched"] == 599 for r in ROLES)
        assert geo["release"]["route_calls"] == geo["trial"]["route_calls"]
        vertical = geo["trial"]["cache"]["racing_row_geometry"]
        assert vertical["hits"] + vertical["misses"] == geo["trial"]["route_calls"]
        hits += vertical["hits"]
        calls += geo["trial"]["route_calls"]
        for r in ROLES:
            route_ns[r] += geo[r]["route_ns"]
        matched += 599
        if name not in timed:
            continue
        passes = road["passes"]
        assert len(passes) == REG["passes"]
        for i, pair in enumerate(passes):
            assert tuple(pair) == (ROLES if i % 2 == 0 else ROLES[::-1])
            assert all(
                pair[r]["matched"] == road["warm"][r]["matched"] == 599 for r in ROLES
            )
        summary = summarize(passes)
        assert all(road[k] == summary[k] for k in summary)
        rows[name] = summary
        for role in ROLES:
            sums[role] += median(p[role]["total_ns"] for p in passes)
    pct = 100 * (1 - sums["trial"] / sums["release"])
    faster = sum(row["saving_pct"] > 0 for row in rows.values())
    passed = pct >= REG["archive_min_pct"] and faster >= REG["quicker_roads"]
    assert (round(pct, 3), faster, passed) == (
        report["saving_pct"],
        report["quicker_roads"],
        report["passed"],
    )
    return dict(
        matched=matched,
        timed=rows,
        saving_pct=round(pct, 3),
        faster=faster,
        passed=passed,
        sum_episode_ms={r: round(v / 1e6, 3) for r, v in sums.items()},
        planner_ms={r: round(v / 1e6, 3) for r, v in route_ns.items()},
        repeated_vertical_geometry=hits,
        route_calls=calls,
    )


def rebuild_audits(folder, players):
    for name in (*ROLES, "kit"):
        target = folder / name
        if not target.exists():
            target.symlink_to(players / name, target_is_directory=True)
    for r in ROLES:
        p = folder / (r + "-audit.json")
        before = read(p)
        subprocess.run(
            [sys.executable, HERE / "hosted.py", "audit", folder, r], check=True
        )
        assert read(p) == before
    result = native(folder)
    assert result == read(folder / "live.json")
    labels = read(HERE / "card-labels.json")
    cards = {}
    for role, crops in extract(folder).items():
        crash_frames = result["roles"][role]["crash_frames"]
        cards[role] = []
        for (row, _), crash in zip(crops, crash_frames, strict=True):
            assert crash <= row["frame"] < crash + 4
            cards[role].append(dict(**row, printed=labels[row["score_crop"]]))
    result["pictured_cards"] = cards
    return result


def compare(root, players, published=False):
    manifest = read(HERE / "archives.json") if published else None
    modes = ["archive", "fresh"]
    repeated = (
        "repeat" in manifest["assets"]
        if published
        else (root / "repeat-receipt.json").exists()
    )
    if repeated:
        modes.append("repeat")
    for mode in modes:
        folder = root / mode
        if published:
            asset = manifest["assets"][mode]
            bundle = root / (mode + ".tar.zst")
            bundle.write_bytes(fetch(asset["url"]))
            unpack_archive(asset, bundle, folder)
            assert asset["run"] == int(read(folder / "host.json")["run"])
        host = read(folder / "host.json")
        assert host["system"] == "Linux" and host["order"] == REG["order"]
        assert host["stage"] == read(folder / "stage.json")
        assert host["stage"]["notebook"] == IDS["release"]["notebook"]
        assert read(folder / "builds.json") == IDS
        assert read(folder / "portable/package.json") == read(HERE / "package.json")
    cpu = read(root / "archive/cpu.json")
    assert cpu == read(HERE / "ubuntu-cpu.json")
    assert cpu["system"] == "Linux" and isinstance(cpu["cpu"], int)
    linux = episode_times(cpu)
    mac = episode_times(read(HERE / "mac-cpu.json"))
    live = {
        mode: rebuild_audits(root / mode, players)
        for mode in modes
        if mode != "archive"
    }
    assert ("repeat" in live) == (not live["fresh"]["gates"]["clock"])
    reported = live.get("repeat", live["fresh"])
    return dict(
        ubuntu=linux,
        mac=mac,
        native=live,
        passes_timing_gates=linux["passed"] and reported["passed"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument(
        "--players", type=Path, help="Use already verified local notebook installs."
    )
    args = parser.parse_args()
    root = args.root.resolve()
    if args.players:
        result = compare(root, args.players.resolve())
        save(HERE / "results.json", result)
    else:
        root.mkdir(parents=True, exist_ok=False)
        players = root / "players"
        prepare(players)
        result = compare(root, players, published=True)
        assert result == read(HERE / "results.json")
        assert (
            sha256((players / "trial.ipynb").read_bytes()).hexdigest()
            == IDS["trial"]["notebook"]
        )
    print("Reconstructed timing gates:", result["passes_timing_gates"])
