"""Verify the installed command and the ten-minute solo Cavebots receipts."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from check_trials import (
    HERE,
    ROSTER,
    STUDY,
    audit_file,
    entry_modes,
    read,
    run,
    source_identity,
)


def native_race():
    with (
        TemporaryDirectory() as tmp,
        tarfile.open(HERE / "installed-race.tar.xz") as tape,
    ):
        assert all(m.isfile() or m.isdir() for m in tape)
        tape.extractall(tmp, filter="data")
        root = Path(tmp)
        folder = root / "native-stock"
        installed = read(root / "native-install.json")
        launcher = sha256((ROSTER / "rehearse-cave-worker.py").read_bytes()).hexdigest()
        assert (
            installed["launcher"]
            == read(folder / "kit.json")["rehearse.py"]
            == launcher
        )
        assert (
            installed["name"] == "rehearse_public.py"
            and installed["temp_directories_after"] == []
        )
        assert installed["options"] == [
            "--game",
            "off_line",
            "--minutes",
            "0.1",
            "--gateway-disk-temp",
        ]
        notebook, _, _ = entry_modes(folder, STUDY)
        registry = root / "request.json"
        registry.write_text(
            json.dumps({"default_minutes": 0.1, "games": {"off_line": {}}})
        )
        assert read(folder / "gateway/result.json") == {"Succeeded": True}
        report = audit_file(
            folder / "gateway/submission.parquet",
            registry=registry,
            participant_log=folder / "participant/process.log",
        )
        (row,) = report["games"]
        assert report["complete"] and row["elapsed_s"] == 6 and row["scheduled"] == 29
        return dict(
            notebook=notebook["sha256"],
            launcher=launcher,
            seconds=row["elapsed_s"],
            applied=row["replies"],
            scheduled=row["scheduled"],
            reading=row["reading"],
        )


def relaunches(archive=HERE / "memory-long.tar.xz"):
    with tarfile.open(archive) as tape:
        rows = [
            json.loads(line)
            for line in gzip.decompress(
                tape.extractfile("./pressure.jsonl.gz").read()
            ).splitlines()
        ]
    seen = 0
    transitions = []
    for i, row in enumerate(rows):
        current = row["logged_relaunches"]
        assert current >= seen
        if current == seen:
            continue
        start = next(
            s for s in rows[: i + 1] if row["boot_ns"] - s["boot_ns"] <= 60_000_000_000
        )
        transitions.append(
            dict(
                log_count=current,
                utc_ns=row["utc_ns"],
                prior_sampled_s=round((row["boot_ns"] - start["boot_ns"]) / 1e9, 2),
                prior_memory_stall_s=round(
                    (
                        row["memory_pressure_us"]["full"]
                        - start["memory_pressure_us"]["full"]
                    )
                    / 1e6,
                    3,
                ),
                prior_major_faults=row["vm"]["pgmajfault"] - start["vm"]["pgmajfault"],
                prior_io_stall_s=round(
                    (row["io_pressure_us"]["full"] - start["io_pressure_us"]["full"])
                    / 1e6,
                    3,
                ),
            )
        )
        seen = current
    assert all("departed_processes" in r for r in rows)
    profiles = [
        r["process_rss"]
        for r in rows
        if r["game_started"] and not r["evaluation_complete"] and "process_rss" in r
    ]
    memory = {}
    for key in ("notebook_kib", "largest_browser_kib"):
        observed = [p[key] for p in profiles if p[key] is not None]
        memory[key] = dict(samples=len(observed), peak=max(observed, default=None))
    return transitions, sum(r["departed_processes"] for r in rows), memory


def host_window(path):
    with gzip.open(path, "rt") as stream:
        rows = [json.loads(line) for line in stream]
    assert len(rows) >= 2
    assert all(a["utc_ns"] < b["utc_ns"] for a, b in zip(rows, rows[1:]))
    a, b = rows[0], rows[-1]
    assert all(r["high_bytes"] == a["high_bytes"] for r in rows)
    return dict(
        samples=len(rows),
        interval_s=round((b["utc_ns"] - a["utc_ns"]) / 1e9, 2),
        sampled_from_utc_ns=a["utc_ns"],
        sampled_to_utc_ns=b["utc_ns"],
        memory_high_bytes=a["high_bytes"],
        peak_bytes=max(r["current_bytes"] for r in rows),
        memory_high_events=b["memory_events"]["high"] - a["memory_events"]["high"],
        oom_kills=b["memory_events"]["oom_kill"] - a["memory_events"]["oom_kill"],
        memory_stall_s=round((b["full_pressure_us"] - a["full_pressure_us"]) / 1e6, 3),
        major_faults=b["major_faults"] - a["major_faults"],
    )


def check():
    launcher = source_identity(solo=True)
    assert (HERE / "solo-worker-exit.txt").read_text().strip() == "0"
    native = native_race()
    row = run("memory-long", minutes=10, min_replies=1)
    candidate = read(HERE.parent / "worker-stock/gateway/gga_run_details.json")[
        "per_game_results"
    ]
    third = next(r for r in candidate if r["game_id"] == "cavebots")
    assert row["seed"] == third["seed"] and row["notebook"] == native["notebook"]
    assert row["sampler_error"] is None and row["guest"]["sampled_evaluation_end"]
    marks, departed, rss = relaunches()
    assert (marks[-1]["log_count"] if marks else 0) == row["browser_relaunches"]
    fix = read(HERE / "linux-departed.json")
    journal = read(HERE / "solo-journal.json")
    assert (
        journal["stock_archive"]
        == sha256((HERE / "memory-long.tar.xz").read_bytes()).hexdigest()
    )
    assert (
        journal["journal_status"] == "recovered"
        and journal["entries"] >= journal["kernel_entries"] > 0
    )
    assert (
        fix["errno"] == 22
        and fix["examined"] == 2
        and fix["departed"] == 1
        and fix["surviving_mounts_matched"]
    )
    return dict(
        launcher=launcher,
        native_race=native,
        previous_third_game_seconds=third["elapsed_s"],
        solo=row,
        observed_relaunches=marks,
        departed_process_reads=departed,
        sampled_process_rss=rss,
        host_partial_window=host_window(HERE / "host-window.jsonl.gz"),
        journal=dict(
            entries=journal["entries"],
            kernel_entries=journal["kernel_entries"],
            matching_events=len(journal["events"]),
        ),
        linux_fix=fix,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
