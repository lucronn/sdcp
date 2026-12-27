"""Read the original save files, organizer output and the linked participant's replies."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from submission_output import audit_file, episode_coverage, participant_health


def read(path):
    return json.loads(path.read_bytes())


def summarize(circuit, identity, saves=None, expected_helpers=None):
    receipt = read(circuit / "practice.json")
    details = read(circuit / "gga_run_details.json")
    actual = read(circuit / "notebook/listening.json")
    assert receipt["notebook_sha256"] == actual["notebook_sha256"] == identity
    health = participant_health(circuit / "notebook/server.log")
    assert health["clean"], health
    names = receipt["game_order"]
    assert len(names) == 4 and set(names) == {
        "off_line",
        "blarglike",
        "cavebots",
        "asteroid_capitalist",
    }
    rows = {r["game_id"]: r for r in audit_file(circuit / "submission.parquet")["rows"]}
    assert set(rows) == set(names)
    games = {}
    for name, episode, native in zip(
        names, receipt["episodes"], details["per_game_results"], strict=True
    ):
        assert name == episode["game"] == native["game_id"]
        assert (
            episode["notebook_sha256"] == identity
            and episode["source_sha256"] == receipt["source_sha256"]
        )
        folder = circuit / episode["evidence_directory"]
        turns = [
            json.loads(line)
            for line in (folder / "turns.jsonl").read_bytes().splitlines()
        ]
        assert len(turns) == episode["steps"] == native["steps"]
        frames = [t["frame"] for t in turns]
        assert frames == sorted(set(frames)) and all(
            t["fps"] == 20 and t["grid_frames"] == 4 for t in turns
        )
        covered = episode_coverage(name, 30, rows[name], native)
        assert episode["gateway_row"]["score"] == rows[name]["score"]
        assert episode["raw_score"] == native["score"]
        errors = {k: episode[k] for k in ("agent_errors", "refused", "dropped")}
        pictures = native["picture_stats"]["drawn"]
        missing = sorted(set(range(4, 600, 4)).difference(frames))
        games[name] = dict(
            seconds=covered["elapsed_s"],
            pictures=pictures,
            steps=len(turns),
            replies=covered["replies"],
            scheduled=covered["scheduled"],
            missing_frames=missing,
            problems=covered["problems"],
            errors=errors,
            raw_score=native["score"],
            saved_score=rows[name]["score"],
            seed=native["seed"],
        )
    report = dict(notebook=identity, participant=health, games=games)
    if saves:
        original = read(saves / "saves.json")
        assert set(original) == {"nested", "flat"}
        report["saves"] = {}
        for layout in original:
            saved = audit_file(saves / layout / "submission.parquet")
            entry = read(saves / layout / "entry.json")
            assert saved["kind"] == "save_placeholder"
            assert entry["notebook_sha256"] == original[layout]["notebook"] == identity
            assert (
                entry["sdk_path"] == original[layout]["sdk"]
                and saved["rows"] == original[layout]["rows"]
            )
            assert entry["cells"] == original[layout]["cells"]
            helpers = entry["compiled_helpers"]
            if expected_helpers is None:
                # The original six-library records predate the package manifest.
                assert len(set(helpers)) == len(helpers) == 6
            else:
                assert helpers == original[layout]["compiled_helpers"]
                assert sorted(helpers) == sorted(expected_helpers)
            report["saves"][layout] = original[layout]
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("circuit", type=Path)
    cli.add_argument("--saves", type=Path)
    cli.add_argument("--selection", type=Path, default=HERE / "release.json")
    cli.add_argument(
        "--check",
        type=Path,
        help="Compare the recomputed report to a saved measurement",
    )
    args = cli.parse_args()
    selection = read(args.selection)
    report = summarize(args.circuit, selection["notebook"], args.saves, selection.get("native_helpers"))
    if args.check:
        assert report == read(args.check)
    print(json.dumps(report, indent=2, allow_nan=False))
