"""Check the selected public installation against the actual line-click episode."""

import json
import subprocess
import sys
import tarfile
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pyarrow.parquet as pq
from circuit import BENCH, HERE, read, write

sys.path.insert(0, str(BENCH / "submission-output"))
from sync_notebook import selected_release, sync

GAME = "room-c"


def actions(content):
    return [
        (r["frame"], r["tool"], r["params"], r["image_sha256"])
        for r in map(json.loads, content.splitlines())
    ]


def verify(original, archive, report):
    pin = read(HERE / "release.json")
    assert all(report[k] == v for k, v in pin.items())
    assert set(report["installs"]) == {"fresh", "project"}
    for install in report["installs"].values():
        assert (
            install["notebook"] == pin["notebook"]
            and install["link"] == f"by-sha256/{pin['notebook']}.ipynb"
        )
    with tarfile.open(original) as live, tarfile.open(archive) as current:
        events = actions(live.extractfile(f"trial/games/{GAME}/turns.jsonl").read())
        assert (
            json.load(live.extractfile(f"trial/games/{GAME}/practice.json"))["seed"]
            == report["seed"]
        )
        rerun = actions(current.extractfile("turns.jsonl").read())
        game = json.load(current.extractfile("practice.json"))
        (native,) = json.load(current.extractfile("gga_run_details.json"))[
            "per_game_results"
        ]
        listener = json.load(current.extractfile("notebook/listening.json"))
        saved = pq.read_table(
            BytesIO(current.extractfile("submission.parquet").read())
        ).to_pylist()
        assert (
            saved == [game["gateway_row"]] and native["game_id"] == game["game"] == GAME
        )
        assert listener["notebook_sha256"] == game["notebook_sha256"] == pin["notebook"]
        assert (
            native["status"] == "ok"
            and game["seed"] == native["seed"] == report["seed"]
        )
        assert (
            game["dropped"]
            == game["refused"]
            == game["agent_errors"]
            == native["action_errors"]
            == 0
        )
        assert len(events) == len(rerun) == game["steps"] == native["steps"] == 149
        assert report["identical_decisions"] == len(events)
        assert all(a[:3] == b[:3] for a, b in zip(events, rerun, strict=True))
        assert (
            sum(a == b for a, b in zip(events, rerun, strict=True))
            == report["identical_decision_pictures"]
        )
        assert [
            a[0] for a, b in zip(events, rerun, strict=True) if a[3] != b[3]
        ] == report["different_picture_frames"]
        row = read(HERE / "control-games.json")["players"]["trial"]["games"][GAME]
        assert sum(r[1] == "click" for r in rerun) == row["actions"]["click"]
        frame = round(row["won_s"] * 20)
        assert row["won_s"] == report["pictured_finish_s"]
        assert next(r for r in rerun if r[0] == frame) == next(
            r for r in events if r[0] == frame
        )
    return len(events)


def install(project, kit, original, out):
    out.mkdir(parents=True)
    pin = read(HERE / "release.json")
    selected = selected_release(include_source=True)
    assert all(pin[k] == selected[k] for k in pin)
    installs = {}
    for name, path in (("fresh", out / "fresh"), ("project", project)):
        path.mkdir(parents=True, exist_ok=True)
        result = sync(path)
        check = sync(path, check=True)
        entry = path / check["entry"]
        assert (
            check["notebook"]
            == pin["notebook"]
            == sha256(entry.read_bytes()).hexdigest()
            and not check["changed"]
        )
        installs[name] = {
            "notebook": check["notebook"],
            "entry": check["entry"],
            "updated": result["changed"],
            "link": str(entry.readlink()),
        }
    game = out / "game"
    with (out / "practice.log").open("x") as log:
        subprocess.run(
            [
                sys.executable,
                project / "practice_notebook.py",
                project / installs["project"]["entry"],
                game,
                "--official",
                kit,
                "--game",
                GAME,
                "--minutes",
                ".5",
                "--practice-date",
                "2032-06-15",
                "--practice-seed-salt",
                "fifteen-controls",
                "--reuse-tool-catalog",
                "--hash-frames",
            ],
            cwd=project,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    status = read(game / "practice.json")
    archive = out / "installed-entry.tar.gz"
    with tarfile.open(archive, "x:gz", compresslevel=5) as packed:
        for name in (
            "practice.json",
            "turns.jsonl",
            "gga_run_details.json",
            "submission.parquet",
            "notebook/listening.json",
        ):
            packed.add(game / name, arcname=name)
    after = actions((game / "turns.jsonl").read_bytes())
    with tarfile.open(original) as live:
        before = actions(live.extractfile(f"trial/games/{GAME}/turns.jsonl").read())
    report = dict(
        **pin,
        game=GAME,
        seed=status["seed"],
        installs=installs,
        identical_decisions=sum(
            a[:3] == b[:3] for a, b in zip(before, after, strict=True)
        ),
        identical_decision_pictures=sum(
            a == b for a, b in zip(before, after, strict=True)
        ),
        different_picture_frames=[
            a[0] for a, b in zip(before, after, strict=True) if a[3] != b[3]
        ],
        pictured_finish_s=read(HERE / "control-games.json")["players"]["trial"][
            "games"
        ][GAME]["won_s"],
    )
    verify(original, archive, report)
    write(out / "installed-entry.json", report)
    print(GAME, report["identical_decisions"], report["identical_decision_pictures"])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("project", "kit", "original", "out"):
        p.add_argument(n, type=lambda s: Path(s).resolve())
    install(**vars(p.parse_args()))
