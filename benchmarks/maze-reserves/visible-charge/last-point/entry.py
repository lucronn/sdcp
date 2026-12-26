"""Install the public candidate in a fresh registry and play through the regular practice command."""

from argparse import ArgumentParser
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from outcomes import ledger, read, save

sys.path.insert(0, str(HERE.parents[2] / "submission-output"))
from sync_notebook import NAME, PUBLIC, reconcile, selected_release


def compare(original, game, entry, *, isolated_registry=True):
    a, b = (read(d / "practice.json") for d in (original, game))
    (result,) = read(game / "gga_run_details.json")["per_game_results"]
    assert result["status"] == "ok" and result["elapsed_s"] == b["game_s"] == 200
    assert (
        a["seed"] == b["seed"] == result["seed"]
        and a["notebook_sha256"]
        == b["notebook_sha256"]
        == sha256(entry.read_bytes()).hexdigest()
    )
    assert b["agent_errors"] == b["refused"] == b["dropped"] == 0
    assert b["practice_score"]["value"] == a["practice_score"]["value"] == 192
    first, second = ledger(original), ledger(game)
    assert len(first) == len(second) == result["steps"] == b["steps"] == 999
    matches = 0
    for index, (left, right) in enumerate(zip(first, second, strict=True), 1):
        assert left["frame"] == right["frame"] == index * 4
        assert (left["tool"], left["params"]) == (right["tool"], right["params"])
        matches += left["image_sha256"] == right["image_sha256"]
    pin = read(HERE / "candidate.json")
    return dict(
        release=pin["release"],
        notebook=b["notebook_sha256"],
        isolated_registry=isolated_registry,
        link=str(entry.readlink()),
        seconds=b["game_s"],
        seed=b["seed"],
        matched_actions=len(second),
        identical_pictures=matches,
        peak=b["practice_score"]["value"],
    )


def rehearse(project, kit, original, work):
    work.mkdir(parents=True)
    pin = read(HERE / "candidate.json")
    link = f"[Download the selected contest notebook]({PUBLIC}{pin['release']}/{NAME})"
    metadata = selected_release(readme=link, include_source=True)
    assert all(pin[k] == metadata[k] for k in pin)
    registry = work / "fresh/runs/verified-notebooks"
    registry.mkdir(parents=True)
    reconcile(registry, metadata)
    assert not reconcile(registry, metadata, check=True)
    entry = registry / "current.ipynb"
    game = work / "practice-entry"
    with (work / "practice-entry.log").open("wb") as log:
        subprocess.run(
            [
                sys.executable,
                project / "practice_notebook.py",
                entry,
                game,
                "--official",
                kit,
                "--games",
                "blarglike",
                "--minutes",
                str(200 / 60),
                "--practice-date",
                "2035-11-12",
                "--reuse-tool-catalog",
                "--hash-frames",
                "--maze-motion",
            ],
            cwd=project,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            env={**os.environ, "GGA_PER_GAME_CAP_S": "900"},
        )
    save(work / "practice-entry.json", compare(original, game, entry))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("project", "kit", "original", "work"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    rehearse(*(v.resolve() for v in (a.project, a.kit, a.original, a.work)))
