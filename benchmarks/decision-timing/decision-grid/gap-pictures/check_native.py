"""Reconcile ordinary practice archives with their organizer receipts and gap JPEGs."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import tarfile

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from practice_grid import decision_grid

NOTEBOOK = "f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734"
AGENT = "e49fe03469dfc3a4e9079b0be3c128a4180039d9f5180089a4aa0fdf288f1976"
LIMIT = 2_000_000


def read(tape, path):
    return tape.extractfile(path).read()


def document(tape, path):
    return json.loads(read(tape, path))


def evidence(rows, images, admitted, enabled):
    saved = skipped = 0
    assert "gap_pictures" not in rows[0]
    for first, second in zip(rows, rows[1:]):
        pair = decision_grid((first, second))
        cell = second.get("gap_pictures")
        if not enabled or not pair["gaps"]:
            assert cell is None
            continue
        hashes = [r["image_sha256"] for r in (first, second)]
        sizes = {r["image_sha256"]: r["image_bytes"] for r in (first, second)}
        new = {key: size for key, size in sizes.items() if key not in admitted}
        fits = sum(admitted.values()) + sum(new.values()) <= LIMIT
        assert cell == dict(issued_frame=first["frame"], next_frame=second["frame"],
                            missed_points=pair["unobserved_points"], image_sha256=hashes,
                            stored=fits)
        if fits:
            assert all(len(images[key]) == size for key, size in sizes.items())
            admitted.update(new)
            saved += 1
        else:
            skipped += 1
    return saved, skipped


def practice(tape, mode):
    enabled = mode != "default"
    prefix = mode + "/"
    result = document(tape, prefix + "practice.json")
    details = document(tape, prefix + "gga_run_details.json")
    listening = document(tape, prefix + "notebook/listening.json")
    scores = pl.read_parquet(BytesIO(read(tape, prefix + "submission.parquet"))).to_dicts()
    identity = json.loads((HERE / "delay-identity.json").read_bytes())
    assert identity["parent"] == NOTEBOOK
    book, source = (identity["notebook"], identity["agent"]) if mode == "delay" else (NOTEBOOK, AGENT)
    assert listening["notebook_sha256"] == result["notebook_sha256"] == book
    assert result["source_sha256"] == source and result["practice_date"] == "2026-07-23"
    games = {"cave": ["cavebots"], "delay": ["blarglike"]}.get(mode, ["off_line", "blarglike"])
    episodes_in_run = result["episodes"] if "episodes" in result else [result]
    assert [episode["game"] for episode in episodes_in_run] == games
    if len(games) > 1:
        assert result["game_order"] == games
    pictures = {Path(name).stem: read(tape, name) for name in tape.getnames()
                if name.startswith(prefix + "gap-pictures/")}
    assert all(sha256(buf).hexdigest() == key for key, buf in pictures.items())
    admitted = {}
    saved = skipped = 0
    episodes = {}
    for game, episode, stock, score in zip(games, episodes_in_run,
                                           details["per_game_results"], scores, strict=True):
        folder = prefix if len(games) == 1 else prefix + "games/" + game + "/"
        rows = list(map(json.loads, read(tape, folder + "turns.jsonl").splitlines()))
        assert episode == document(tape, folder + "practice.json")
        assert episode["game"] == stock["game_id"] == score["game_id"] == game
        assert episode["gateway_row"] == score
        assert episode["source_sha256"] == source and episode["notebook_sha256"] == book
        assert episode["minutes"] == (2 if mode == "cave" else 0.1)
        assert episode["game_s"] == stock["elapsed_s"] and stock["status"] == "ok"
        if mode != "cave":
            assert episode["game_s"] == 6 and episode["wall_capped_s"] is None
        elif episode["wall_capped_s"] is not None:
            assert episode["wall_capped_s"] == stock["render_stats"]["wall_capped_s"] == episode["game_s"]
            ending = read(tape, "native-cave.log").decode().splitlines()[-1]
            assert ending.startswith(f"RuntimeError: cavebots stopped at {episode['game_s']:g} of 120 game seconds")
        assert len(rows) == episode["steps"] == stock["steps"]
        applied = stock["cadence_stats"]["replies"]
        assert 0 < applied <= len(rows)
        assert episode["frame_hashes"] == dict(frames=len(rows), jpeg_bytes=sum(r["image_bytes"] for r in rows))
        assert episode["agent_errors"] == stock["action_errors"] == 0
        assert episode["refused"] == stock["cadence_stats"]["refused"] == 0
        assert episode["dropped"] == stock["dropped"] == 0
        grid = decision_grid(rows)
        assert grid == episode["decision_grid"]
        assert all(re.fullmatch("[0-9a-f]{64}", r["image_sha256"]) and r["image_bytes"] > 0 for r in rows)
        n, m = evidence(rows, pictures, admitted, enabled)
        saved += n
        skipped += m
        episodes[game] = dict(requested_seconds=round(episode["minutes"] * 60),
                              game_seconds=episode["game_s"], wall_capped=episode["wall_capped_s"] is not None,
                              received=len(rows), counted_by_game=applied,
                              first_frame=grid["first_frame"], last_frame=grid["last_frame"],
                              missing_between_observations=grid["unobserved_points"],
                              gap_causes=grid["missed_points"])
        if mode == "delay":
            index = next(i for i, row in enumerate(rows) if row["seconds"] >= identity["seconds_at_or_after"])
            issued, following = rows[index:index + 2]
            pair = following["gap_pictures"]
            assert pair["issued_frame"] == issued["frame"] and pair["stored"]
            assert issued["relay_ms"] >= identity["pause_seconds"] * 1000
            ack = following["previous"]
            assert ack["ok"] and ack["tool"] == issued["tool"] and ack["wall_latency_s"] >= 0.64
            assert ack["received_frame"] >= issued["frame"] + issued["grid_frames"]
            for row in (issued, following):
                original = read(tape, prefix + f"opening/{row['frame']:05}.jpg")
                assert pictures[row["image_sha256"]] == original
            episodes[game]["delayed_reply"] = dict(issued=issued["frame"], following=following["frame"],
                                                   relay_ms=issued["relay_ms"], missed=pair["missed_points"])
    assert set(pictures) == set(admitted)
    budget = dict(limit_bytes=LIMIT, saved_jpeg_bytes=sum(admitted.values()),
                  distinct_images=len(admitted), saved_pairs=saved, skipped_for_budget=skipped)
    if enabled:
        assert document(tape, prefix + "gap-pictures.json") == budget
    else:
        assert prefix + "gap-pictures.json" not in tape.getnames() and not pictures
    return dict(games=episodes, gap_evidence=budget if enabled else None)


def host_record(host):
    with tarfile.open(HERE / f"{host}-native.tar.xz") as tape:
        installation = document(tape, "installation.json")
        assert installation["host"] == host
        assert installation["previous_runner"] != installation["installed_runner"]
        assert installation["selected_before"] == installation["selected_after"] == NOTEBOOK
        for key, path in (("collector", HERE / "practice_gap_pictures.py"),
                          ("test", HERE / "test_gap_pictures.py"),
                          ("grid", HERE.parent / "practice_grid.py")):
            assert sha256(path.read_bytes()).hexdigest() == installation[key]
        replay = read(tape, "installed-replay.json")
        assert replay == (HERE / "replay.json").read_bytes()
        suite = read(tape, "suite.log").decode()
        assert suite.rstrip().endswith("OK")
        tests = int(re.search(r"^Ran (\d+) tests in ", suite, re.MULTILINE)[1])
        modes = ("opt", "default", "cave", "delay") if host == "linux" else ("opt", "default")
        return dict(installed_runner=installation["installed_runner"], suite_tests=tests,
                    runs={mode: practice(tape, mode) for mode in modes})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("mac", "linux"), nargs="?")
    args = parser.parse_args()
    hosts = [args.host] if args.host else ["linux", "mac"]
    print(json.dumps({host: host_record(host) for host in hosts}, indent=2))
