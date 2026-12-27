"""Read the game's original files and verify the hosted notebook, input and timing evidence."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROSTER = HERE.parent
sys.path[:0] = [
    str(ROSTER / "owned-reader"),
    str(ROSTER.parents[1] / "racing-health/car-ink-bounds/stock-linux"),
]
from verify import games
from submission_output import audit_file
from clock_budget import game_budget


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_archive(archive, expected_sha256, architecture, release_file):
    """Restore and independently check the original organizer files in a hosted artifact."""
    if digest(archive) != expected_sha256:
        raise ValueError(f"Unexpected archive digest for {architecture}")
    with TemporaryDirectory() as temp, ZipFile(archive) as pack:
        pack.extractall(temp)
        proof = Path(temp) / "proof"
        summary = verify(proof, architecture, release_file=release_file)
        assert summary == read(proof / "summary.json")
        details = read(proof / "gateway/gga_run_details.json")
    return summary, details


def verify(folder, architecture, *, release_file=None):
    pins = read(HERE / "inputs.json")
    release = {}
    if release_file is not None:
        release = read(release_file)
        pins.update({key: release[key] for key in ("release", "notebook", "source")})
    stage = read(folder / "stage.json")
    machine = read(folder / "machine.json")
    assert stage["notebook"] == pins["notebook"] and stage["source"] == pins["source"]
    assert (
        stage["sdk_commit"] == pins["commit"]
        and stage["verified_files"] == len(pins["files"]) == 102
    )
    assert stage["game_assets"] == 62
    kit = read(folder / "kit.json")
    canonical = read(ROSTER / "owned-reader/arm-linux/full/kit.json")
    assert kit.pop("hosted_runner.py") == digest(HERE / "hosted_runner.py")
    assert kit.pop("cell_runner_sha256") == canonical.pop("rehearse.py")
    assert kit == canonical and read(folder / "provenance.json") == read(
        ROSTER / "owned-reader/arm-linux/full/provenance.json"
    )
    assert (
        machine["architecture"] == architecture
        and machine["cpus"] > 0
        and machine["playwright"] == "1.60.0"
    )
    # Earlier archive pins predate the compiler input list.
    legacy = {
        "jpeg_rows_v1.so",
        "change_grid_v1.so",
        "clear_search_v1.so",
        "mask_windows_v1.so",
        "merge_board_v1.so",
        "race_resize_v1.so",
    }
    required = release.get("native_helpers", sorted(legacy))
    assert required and required == sorted(set(required))
    helpers = read(folder / "helpers.json")
    assert sorted(helpers) == required and all(
        item["machine"] == {"x86_64": 62, "aarch64": 183}[architecture]
        for item in helpers.values()
    )
    notebook = read(folder / "notebook.json")
    assert notebook["sha256"] == pins["notebook"]
    placeholders = {}
    for role in ("save-competition", "save-dataset", "participant"):
        entry = read(folder / role / "entry.json")
        assert (
            entry["notebook_sha256"] == pins["notebook"]
            and entry["agent_sha256"] == stage["agent"]
        )
        assert (
            entry["cells"] == len(notebook["code_cells"])
            and sorted(entry["compiled_helpers"]) == required
        )
        prefix = "" if role == "save-dataset" else "competitions/"
        assert (
            entry["sdk_path"]
            == f"/kaggle/input/{prefix}generalist-gaming-agent/kaggle_evaluation/gga/gga_inference_server.py"
        )
        if role.startswith("save-"):
            placeholders[role] = audit_file(folder / role / "submission.parquet")[
                "rows"
            ]
            assert placeholders[role] == [{"game_id": "placeholder", "score": 0.0}]
    launch = read(folder / "launch.json")
    assert launch["exit_code"] == 0 and launch["schedule_overrides"] == {}
    assert read(folder / "gateway/result.json") == {"Succeeded": True}
    full = games(folder, read(ROSTER / "games.json"))
    raw = {
        e["game_id"]: e
        for e in read(folder / "gateway/gga_run_details.json")["per_game_results"]
    }
    assert launch["wall_s"] >= full["gateway_wall_s"] > 0
    for row in full["games"]:
        episode = raw[row["game"]]
        assert row["requested_s"] == 600 and row["scheduled_decisions"] == 2999
        row["seed"] = episode["seed"]
        row["drawn_frames"] = (episode.get("picture_stats") or {}).get("drawn")
        if row["drawn_frames"] != row["scheduled_frames"]:
            row["problems"].append("organizer did not draw every scheduled frame")
        if row["browser_relaunches"] != 0 or row["input_timeouts"] != 0:
            row["problems"].append("browser restart or input timeout")
        cadence = episode.get("cadence_stats") or {}
        if any(cadence.get(k) != 0 for k in ("replaced", "reloads")):
            row["problems"].append("replaced input, reload or missing counter")
        row["clock"] = game_budget(episode.get("render_stats"), 600)
    full["qualified"] = full["participant"]["clean"] and all(
        not r["problems"] for r in full["games"]
    )
    return {
        "machine": machine,
        "notebook": pins["notebook"],
        "saves": placeholders,
        "full": full,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("architecture", choices=("aarch64", "x86_64"))
    cli.add_argument("--record", action="store_true")
    cli.add_argument("--release-file", type=Path)
    args = cli.parse_args()
    result = verify(args.folder, args.architecture, release_file=args.release_file)
    file = args.folder / "summary.json"
    if args.record:
        file.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    else:
        assert result == read(file)
    print(args.architecture, "qualified", result["full"]["qualified"])
    for row in result["full"]["games"]:
        print(
            row["game"],
            row["game_s"],
            row["applied_replies"],
            row["drawn_frames"],
            row["problems"],
        )
