"""Build the opt-in practice command and check the unmodified organizer's two ordinary CLI runs."""

import argparse
import gzip
from hashlib import file_digest
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE.parent / "protocol.json").read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def patch_source(source):
    subprocess.run(
        ["patch", "-p1", "-i", HERE / "headed.patch"], cwd=source, check=True
    )
    book = source / "sdcp-contest.ipynb"
    subprocess.run(
        [sys.executable, "build_submission.py", book], cwd=source, check=True
    )
    assert digest(book) == CONFIG["notebook"]


def package(parent, output, source):
    assert digest(parent) == CONFIG["source"]
    with tarfile.open(parent) as original:
        original.extractall(source, filter="data")
        patch_source(source)
        with (
            output.open("xb") as raw,
            gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz,
            tarfile.open(fileobj=gz, mode="w") as archive,
        ):
            for name in sorted(m.name for m in original if m.isfile()):
                data = (source / name).read_bytes()
                if name != "practice_notebook.py":
                    assert data == original.extractfile(name).read()
                meta = tarfile.TarInfo(name)
                meta.size, meta.mode = len(data), 0o644
                archive.addfile(meta, io.BytesIO(data))


def score(raw):
    import polars as pl

    games, moves = {}, {}
    for mode in ("headless", "xvfb"):
        folder = raw / mode
        practice = json.loads((folder / "practice.json").read_bytes())
        (game,) = json.loads((folder / "gga_run_details.json").read_bytes())[
            "per_game_results"
        ]
        (saved,) = pl.read_parquet(folder / "submission.parquet").to_dicts()
        turns = [
            json.loads(line)
            for line in (folder / "turns.jsonl").read_bytes().splitlines()
        ]
        assert practice["notebook_sha256"] == CONFIG["notebook"]
        assert (
            practice["practice_date"] == CONFIG["date"]
            and practice["practice_seed_salt"] == CONFIG["salt"]
        )
        assert (
            practice["seed"] == game["seed"]
            and saved == practice["gateway_row"]
            and saved["score"] == game["normalized_score"]
        )
        stats, cadence = game["render_stats"], game["cadence_stats"]
        assert stats["headless"] is (mode == "headless")
        moves[mode] = [(row["frame"], row["tool"], row["params"]) for row in turns]
        clean = (
            game["status"] == "ok"
            and game["game_id"] == "blarglike"
            and game["elapsed_s"] == 30
            and game["steps"] == cadence["replies"] == len(turns) == 149
            and game["picture_stats"]["drawn"] == 600
            and [r["frame"] for r in turns] == list(range(4, 600, 4))
            and not any(practice[k] for k in ("agent_errors", "refused", "dropped"))
            and not game["action_errors"]
            and not any(
                cadence[k]
                for k in ("refused", "dropped", "replaced", "reloads", "relaunches")
            )
            and not any(
                stats.get(k) for k in ("wall_capped_s", "input_timeouts", "hangs")
            )
            and all(
                r["previous"]["ok"]
                and r["previous"]["tool"] == before["tool"]
                and before["frame"] < r["previous"]["run_frame"] <= r["frame"]
                for before, r in zip(turns, turns[1:])
            )
        )
        games[mode] = dict(
            clean=bool(clean),
            wall_s=stats["episode_wall_s"],
            pictured_score=practice["practice_score"]["value"],
            replies=len(turns),
            drawn=game["picture_stats"]["drawn"],
            renderer=stats["gl_renderer"],
            seed=game["seed"],
            headless=stats["headless"],
            raw_score=game["score"],
            saved_score=saved["score"],
        )
    matching = sum(a == b for a, b in zip(moves["headless"], moves["xvfb"]))
    old, new = games.values()
    return dict(
        games=games,
        matching_controls=matching,
        passes=bool(
            all(g["clean"] for g in games.values())
            and matching == 149
            and old["seed"] == new["seed"]
            and old["pictured_score"] is not None
            and old["pictured_score"] == new["pictured_score"]
        ),
    )


def games(root):
    sys.path.insert(
        0, str(HERE.parents[2] / "submission-output/public-roster/hosted-linux")
    )
    from prepare import stage

    stage(root, notebook_release=CONFIG)
    source = root / "source"
    patch_source(source)
    records = root / "receipts"
    records.mkdir()
    env = os.environ.copy()
    env.pop("DISPLAY", None)
    for mode in ("headless", "xvfb"):
        run = root / mode
        command = [
            sys.executable,
            source / "practice_notebook.py",
            root / "sdcp-contest.ipynb",
            run,
            "--official",
            root / "kit",
            "--games",
            "blarglike",
            "--minutes",
            ".5",
            "--practice-date",
            CONFIG["date"],
            "--practice-seed-salt",
            CONFIG["salt"],
            "--hash-frames",
        ]
        if mode == "xvfb":
            command = ["xvfb-run", "-a", *command, "--headed"]
        with (records / (mode + ".log")).open("w") as log:
            subprocess.run(
                command,
                env=env,
                cwd=source,
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        dest = records / mode
        dest.mkdir()
        for name in (
            "practice.json",
            "gga_run_details.json",
            "submission.parquet",
            "turns.jsonl",
        ):
            shutil.copyfile(run / name, dest / name)
    report = score(records)
    (records / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)
    assert report["passes"]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("games").add_argument("root", type=Path)
    pkg = commands.add_parser("package")
    for key in ("parent", "output", "source"):
        pkg.add_argument(key, type=Path)
    args = cli.parse_args()
    if args.command == "games":
        games(args.root.resolve())
    else:
        package(args.parent.resolve(), args.output.resolve(), args.source.resolve())
