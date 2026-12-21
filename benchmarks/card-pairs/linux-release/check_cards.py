"""Verify the Linux captures and score pictured matches using the published Mac scoring rule."""
import argparse
import json
from io import BytesIO
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

import polars as pl


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


DATES = {"known": ("2026-11-27", "card-edges-nov27"), "fresh": ("2026-12-02", "cards-two-pictures-dec02")}
NAMES = ("parent-known", "trial-known", "trial-fresh", "parent-fresh")


def check(study, repo, render=False):
    cards = repo / "benchmarks/card-pairs"
    assemble = runpy.run_path(str(cards / "brief-faces/verify.py"))["reassemble"]
    scorer = runpy.run_path(str(cards / "picture-reuse/align_faces.py"))
    film = runpy.run_path(str(cards / "color-borders/game_film.py"))["render"]
    check_film = runpy.run_path(str(cards / "color-borders/check_game_film.py"))["verify"]
    release = read(cards / "brief-faces/identity.json")
    prior = read(cards / "brief-faces/results.json")["games"]
    build = read(study / "linux-build.json")
    assert build["arch"] == "aarch64" and build["os"].startswith("Debian GNU/Linux 13")
    assert build["notebook"] == release["candidate"] and build["agent"] == release["agent"]
    assert build["source"] == release["source"] and sorted(build["helpers"]) == release["native_helpers"]
    initial = (study / "initial-suite.txt").read_text()
    assert "Ran 491 tests" in initial and initial.endswith("FAILED (failures=2)\n")
    assert "test_thin_printed_five_survives_jpeg_antialiasing" in initial
    assert "test_low_contrast_bevel_does_not_join_the_gutter" in initial
    assert any(s.startswith("fonts-dejavu-core\t") for s in build["fonts"])
    assert build["organizer"] == read(cards / "deck-choice/fixture.json")["organizer"]
    suite = (study / "suite.txt").read_text()
    assert f"Ran {release['tests']} tests" in suite and suite.endswith("OK\n") and build["tests"] == release["tests"]
    launches = read(study / "card-launches.json")
    assert [entry["game"] for entry in launches] == list(NAMES)
    assert all(earlier["finished"] <= later["started"] for earlier,later in zip(launches, launches[1:]))
    games = {}
    for name, launch in zip(NAMES, launches, strict=True):
        role, board = name.split("-")
        folder = study / name
        base = None if role == "parent" else study / ("parent-" + board) / "capture.tar.gz"
        with TemporaryDirectory() as temp:
            work = Path(temp)
            archive = work / "fresh-card-inputs.tar.gz"
            files, packets = assemble(folder, base, archive)
            practice = json.loads(files["practice.json"])
            detail, = json.loads(files["gga_run_details.json"])["per_game_results"]
            saved, = pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts()
            turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
            cadence = detail["cadence_stats"]
            identity = release["parent" if role == "parent" else "candidate"]
            assert launch["exit_code"] == 0 and launch["notebook"] == practice["notebook_sha256"] == identity
            assert practice["game"] == detail["game_id"] == "board-1"
            assert (practice["practice_date"], practice["practice_seed_salt"]) == DATES[board]
            assert detail["seed"] == practice["seed"] == prior[name]["seed"]
            assert saved == practice["gateway_row"] and saved["score"] == detail["normalized_score"]
            assert (packets[0]["info"]["width"], packets[0]["info"]["height"]) == (840,700)
            assert not {"title", "game_id", "genre"}.intersection(packets[0]["info"])
            assert all((p["image"],p["frame"]) == (t["image_sha256"],t["frame"])
                       for p,t in zip(packets, turns, strict=True))
            assert len(turns) == practice["steps"] == detail["steps"] == cadence["replies"]
            score = scorer["score"](archive, None, True, True, icons=scorer["aligned_icons"])
            if render:
                write(folder / "pairs.json", score)
                write(folder / "film.json", film(archive, folder / "replay.mp4"))
            assert score == read(folder / "pairs.json")
            for target, source in (("game-film.json","film.json"), ("fresh-shuffle.mp4","replay.mp4"),
                                   ("pictured-pairs.json","pairs.json")):
                (work / target).symlink_to((folder / source).resolve())
            check_film(work)
            complete = (detail["status"] == "ok" and detail["elapsed_s"] == practice["game_s"] == 60
                        and [p["frame"] for p in packets] == list(range(4,1200,4))
                        and not any([detail["action_errors"], detail["dropped"], cadence["refused"],
                                     cadence["dropped"], practice["agent_errors"], practice["wall_capped_s"]]))
            games[name] = dict(seed=detail["seed"], replies=cadence["replies"], full_clock=complete,
                               pairs=score["pictured_pairs"], times=[m["seconds"] for m in score["matches"]],
                               mac_pairs=prior[name]["pairs"], mac_times=prior[name]["times"],
                               raw_score=detail["score"], parquet=saved, renderer=practice["rendering"]["gl_renderer"])
    # The Linux controls are separate full archives. Each revision reuses only its own control.
    sys.path.insert(0, str(cards / "brief-faces"))
    comparison = runpy.run_path(str(cards / "brief-faces/comparison.py"))["render_or_check"]
    def linux_base(name, directory, _repo):
        return directory / "parent-known/capture.tar.gz" if name == "trial-known" else None
    comparison(study, repo, render=render, locate_base=linux_base)
    meets = all(games["trial-"+board]["pairs"] == 5 and
                games["trial-"+board]["pairs"] >= games["parent-"+board]["pairs"] for board in DATES)
    return {"games":games, "met_card_criteria":meets and all(g["full_clock"] for g in games.values())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("repo", type=Path)
    cli.add_argument("--render", action="store_true")
    args = cli.parse_args()
    result = check(args.study, args.repo, args.render)
    if args.render:
        write(args.study / "card-results.json", result)
    else:
        assert result == read(args.study / "card-results.json")
    print(json.dumps(result, indent=2))
