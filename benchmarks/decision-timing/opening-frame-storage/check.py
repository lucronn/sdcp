"""Recheck the organizer files, each retained JPEG and the recorded filesystem allocation."""

import hashlib
from io import BytesIO
import json
from pathlib import Path
import tarfile

import polars as pl


HERE = Path(__file__).resolve().parent
GAMES = ("blarglike", "off_line")
NOTEBOOK = "5221828d4a97c6f66c19a402fb359ff6b3e3c86d6bd8d600d23452899e74fe8b"


def allocation(files):
    blocks = {}
    for item in files.values():
        key = item["device"], item["inode"]
        entry = item["sha256"], item["blocks_512"]
        assert blocks.setdefault(key, entry) == entry
    return len(blocks), 512 * sum(n for _, n in blocks.values())


def read_game(blobs, mode, game, result, episode, table_row):
    prefix = f"{mode}/{game}/"
    receipt = json.loads(blobs[prefix + "practice.json"])
    turns = [json.loads(row) for row in blobs[prefix + "turns.jsonl"].splitlines()]
    files = json.loads(blobs[prefix + "opening-files.json"])
    assert receipt == episode and receipt["notebook_sha256"] == NOTEBOOK
    assert table_row == receipt["gateway_row"] and result["score"] == receipt["raw_score"]
    assert result["status"] == "ok" and result["elapsed_s"] == receipt["game_s"] == 15
    assert result["seed"] == receipt["seed"] and receipt["practice_date"] == "2026-07-23"
    cadence = result["cadence_stats"]
    assert len(turns) == result["steps"] == receipt["steps"] == cadence["replies"]
    assert result["action_errors"] == result["dropped"] == receipt["agent_errors"] == 0
    assert all(cadence[k] == 0 for k in ("refused", "replaced", "dropped", "relaunches", "reloads"))
    assert not turns[0]["previous"] and all(t["previous"].get("ok") is True for t in turns[1:])
    expected = {f"{t['frame']:05d}.jpg": t for t in turns if t["seconds"] <= 12}
    assert set(expected) == set(files)
    for name, item in files.items():
        turn = expected[name]
        jpeg = blobs[f"pictures/{item['sha256']}.jpg"]
        assert hashlib.sha256(jpeg).hexdigest() == item["sha256"] == turn["image_sha256"]
        assert len(jpeg) == item["bytes"] == turn["image_bytes"]
    distinct = len({v["sha256"] for v in files.values()})
    inodes, allocated = allocation(files)
    logical = sum(v["bytes"] for v in files.values())
    if mode == "ordinary":
        assert "opening_storage" not in receipt and inodes == len(files)
        before = allocated
    else:
        storage = receipt["opening_storage"]["first"]
        assert storage["allocated_after"] == allocated and storage["logical_jpeg_bytes"] == logical
        assert storage["frames"] == len(files) and storage["link_unavailable"] == 0
        assert storage["linked"] == len(files) - inodes and inodes == distinct
        # These trials started with independent files. Every alias in the final
        # set originally had its own allocation at this host's block size.
        before = sum(v["blocks_512"] * 512 for v in files.values())
        assert before == storage["allocated_before"]
    displayed = receipt["displayed_peak"]["score"] if game == "blarglike" else receipt["racing"]["best_visible"]
    if "practice_score" in receipt:
        assert displayed == receipt["practice_score"]["value"]
    stats = dict(seed=result["seed"], turns=len(turns), opening_files=len(files), unique_jpegs=distinct,
                 file_inodes=inodes, logical_bytes=logical, before_bytes=before, after_bytes=allocated,
                 saved_bytes=before - allocated, saved_percent=round(100 * (before - allocated) / before, 2),
                 displayed_points=displayed, gateway_reading=receipt["gateway_reading"])
    return stats, {t["frame"]: t for t in turns}


def check_host(host):
    with tarfile.open(HERE / f"{host}.tar.xz") as source:
        blobs = {m.name: source.extractfile(m).read() for m in source if m.isfile()}
    modes = {}
    for mode in ("ordinary", "linked"):
        circuit = json.loads(blobs[f"{mode}/practice.json"])
        details = json.loads(blobs[f"{mode}/gga_run_details.json"])
        table = pl.read_parquet(BytesIO(blobs[f"{mode}/submission.parquet"])).to_dicts()
        assert circuit["game_order"] == list(GAMES) and circuit["notebook_sha256"] == NOTEBOOK
        episodes = {e["game"]: e for e in circuit["episodes"]}
        by_game = {e["game_id"]: e for e in details["per_game_results"]}
        rows = {e["game_id"]: e for e in table}
        assert set(episodes) == set(by_game) == set(rows) == set(GAMES)
        modes[mode] = {g: read_game(blobs, mode, g, by_game[g], episodes[g], rows[g]) for g in GAMES}
    result = {}
    for game in GAMES:
        ordinary, first = modes["ordinary"][game]
        linked, second = modes["linked"][game]
        assert ordinary["seed"] == linked["seed"]
        common = sorted(first.keys() & second.keys())
        controls = ("tool", "params")
        result[game] = dict(ordinary=ordinary, linked=linked,
                            common_frames=len(common),
                            same_delivered_hashes=sum(first[f]["image_sha256"] == second[f]["image_sha256"]
                                                      for f in common),
                            same_requested_controls=sum(all(first[f][key] == second[f][key] for key in controls)
                                                        for f in common),
                            scheduled_per_game=74)
    result["maze_storage_target_met"] = result["blarglike"]["linked"]["saved_percent"] >= 20
    return result


def survey_totals():
    directories = json.loads((HERE / "survey-openings.json").read_bytes())
    reports = json.loads((HERE / "survey-results.json").read_bytes())
    assert [r["directory"] for r in reports] == directories and len(set(directories)) == len(reports)
    assert all(0 <= r["linked"] < r["frames"] and r["allocated_after"] <= r["allocated_before"]
               and r["link_unavailable"] == 0 for r in reports)
    keys = ("frames", "linked", "logical_jpeg_bytes", "allocated_before", "allocated_after")
    return dict(folders=len(reports), **{key: sum(r[key] for r in reports) for key in keys})


def installed_run(host):
    with tarfile.open(HERE / f"{host}.tar.xz") as main:
        pictures = {m.name: main.extractfile(m).read() for m in main if m.name.startswith("pictures/")}
    with tarfile.open(HERE / f"{host}-final.tar.xz") as archive:
        receipt = json.load(archive.extractfile("practice.json"))
        turns = [json.loads(row) for row in archive.extractfile("turns.jsonl")]
        result, = json.load(archive.extractfile("gga_run_details.json"))["per_game_results"]
        row, = pl.read_parquet(BytesIO(archive.extractfile("submission.parquet").read())).to_dicts()
        assert row == receipt["gateway_row"] and result["game_id"] == receipt["game"] == "blarglike"
        assert receipt["seed"] == result["seed"] and result["status"] == "ok"
        assert result["elapsed_s"] == 6 and receipt["notebook_sha256"] == NOTEBOOK
        assert result["cadence_stats"]["replies"] == result["steps"] == len(turns) == 29
        assert receipt["agent_errors"] == result["dropped"] == result["action_errors"] == 0
        assert all(result["cadence_stats"][k] == 0 for k in ("refused", "dropped", "replaced"))
        files = {f"opening/{t['frame']:05d}.jpg": t["image_sha256"] for t in turns}
        assert json.load(archive.extractfile("opening-files.json")) == files
        pictures.update({m.name: archive.extractfile(m).read() for m in archive if m.name.startswith("pictures/")})
        for digest in files.values():
            assert hashlib.sha256(pictures[f"pictures/{digest}.jpg"]).hexdigest() == digest
        measurements = receipt["opening_storage"]["first"]
        assert measurements["frames"] == len(files)
        assert measurements["linked"] == len(files) - len(set(files.values()))
        return dict(verified_frames=len(files), linked=measurements["linked"],
                    seed=result["seed"], saved_bytes=measurements["allocated_before"] - measurements["allocated_after"])


if __name__ == "__main__":
    builds = json.loads((HERE / "builds.json").read_bytes())
    for name, digest in builds["installed_shared_files"].items():
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest
    output = {host: check_host(host) for host in ("mac", "linux")}
    output["historical_copies"] = survey_totals()
    output["installed_runs"] = {host: installed_run(host) for host in ("mac", "linux")}
    print(json.dumps(output, indent=2))
