"""Reconcile the registered row totals, controls, pauses and original missed landing."""

import argparse
from contextlib import ExitStack
from hashlib import file_digest
from io import BytesIO
import json
import lzma
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image
import polars as pl

from run_games import CASES, HERE, ROLES

sys.path.insert(0, str(HERE.parent / "preview"))
from verify import Episode, extract_participant, first_fork, read, read_positions
from plain_board import replay as replay_plain


def game_folder(board, role):
    if board == "known" and role in ("single", "preview"):
        return (
            HERE.parent
            / "preview"
            / {"single": "first-parent", "preview": "first-trial"}[role]
        )
    return HERE / f"{board}-{role}"


def original_approach(episode, plans, camera):
    """Read the left edge from the raw court independently of the contestant."""
    left, top, pitch = camera["first_center_and_pitch"]
    xs, ys = left + np.arange(10) * pitch, top + np.arange(20) * pitch

    def sample(frame):
        with Image.open(BytesIO(episode.images[episode.by_frame[frame]])) as im:
            return np.asarray(im.convert("RGB"), dtype=np.int16)[ys[:, None], xs]

    empty = sample(1)

    def cells(frame):
        y, x = np.where(np.abs(sample(frame) - empty).max(axis=2) >= 80)
        return set(zip(x.tolist(), y.tolist()))

    pile = {(x, y) for x, y in cells(925) if y >= 5}
    positions = {}
    for f in range(940, 1037):
        occupied = cells(f)
        piece = occupied - pile
        assert len(piece) == 4 and pile <= occupied
        positions[f] = min(x for x, _ in piece)
    for frame, (x, target) in plans.items():
        assert target == 2
        if frame >= 940:
            assert positions[frame] == x
    assert set(plans) == set(range(932, 1037, 4))
    for f in range(940, 961, 4):
        i = next(i for i, r in enumerate(episode.rows) if r["frame"] == f)
        request, receipt, packet = (
            episode.rows[i],
            episode.rows[i + 1]["previous"],
            episode.packets[i + 1],
        )
        assert (request["tool"], request["params"]) == (
            "press_key",
            {"key": "ArrowLeft"},
        )
        assert (
            receipt["ok"]
            and f < receipt["run_frame"] <= receipt["received_frame"] <= f + 4
        )
        assert (
            packet["held"]["keys"] == ["ArrowLeft"] and packet["held"]["buttons"] == []
        )
    assert [positions[f] for f in (940, 944, 948, 952, 956, 960, 961, 965)] == [
        7,
        7,
        6,
        5,
        4,
        3,
        2,
        1,
    ]
    return {
        "target_column": 3,
        "first_plan_frame": min(plans),
        "last_plan_frame": max(plans),
        "acknowledged_at_frame_960": 5,
        "pictured_columns_traveled_at_960": positions[940] - positions[960],
        "original_pictures": [
            {"frame": f, "column": x + 1, "jpeg": episode.by_frame[f]}
            for f, x in positions.items()
            if f in (940, 960, 961, 965) or positions.get(f - 1) != x
        ],
    }


def audit_episode(board, role, digest):
    import agent
    import falling_blocks

    folder = game_folder(board, role)
    layout, day, salt, seconds = CASES[board]
    receipt = read(folder / "gateway.json")
    archive = folder / receipt["archive_file"]
    with lzma.open(archive, "rb") as src:
        assert (
            file_digest(src, "sha256").hexdigest() == receipt["uncompressed_tar_sha256"]
        )
    episode = Episode(folder, digest, seconds=seconds)
    with tarfile.open(archive) as tar:
        parquet = pl.read_parquet(
            BytesIO(tar.extractfile("submission.parquet").read())
        ).to_dicts()
    assert parquet == [episode.practice["gateway_row"]] == [receipt["parquet"]]
    assert len(episode.packets) == receipt["steps"] and receipt["game"] == "blocks"
    camera = {
        **read(HERE.parent / "cameras.json")[layout],
        "day": day,
        "seed_salt": salt,
    }
    result = read_positions(episode, camera)
    result.pop("shifts")
    result.update(
        seconds=episode.practice["game_s"],
        errors=episode.practice["agent_errors"],
        refused=episode.practice["refused"],
        dropped=episode.practice["dropped"],
        parquet=parquet,
        original_score=episode.practice["raw_score"],
        last_picture=episode.by_frame[max(episode.by_frame)],
    )
    contestant = agent.UnfamiliarGame()
    pauses, plans, decisions = [], {}, {}
    with ExitStack() as hooks:
        if role.endswith("-timed"):
            horizontal = falling_blocks.HorizontalRun.next_press

            def next_press(prior, obs, sample, target, key):
                run = horizontal(prior, obs, sample, target, key)
                if run is None:
                    pauses.append(
                        dict(
                            frame=obs.frame,
                            key=key,
                            target_column=target + 1,
                            visible_column=sample.column + 1,
                            presses=prior.issued,
                            traveled=abs(sample.column - prior.origin),
                        )
                    )
                return run

            hooks.enter_context(
                patch.object(
                    falling_blocks.HorizontalRun, "next_press", side_effect=next_press
                )
            )
        if (board, role) == ("known", "preview"):
            planner = falling_blocks.placement

            def placement(piece, *args):
                plan = planner(piece, *args)
                if 932 <= frame <= 1036:
                    assert plan is not None
                    plans[frame] = min(x for x, _ in piece), plan[1]
                return plan

            hooks.enter_context(
                patch.object(falling_blocks, "placement", side_effect=placement)
            )
        for row, packet in zip(episode.rows, episode.packets, strict=True):
            frame = packet["frame"]
            obs = SimpleNamespace(
                image=episode.images[packet["image"]],
                frame=frame,
                elapsed_s=packet["seconds"],
                last_action=row["previous"],
                held=packet["held"],
                info=episode.packets[0]["info"],
                frames=[(t, episode.images[k]) for t, k in packet["recent"]],
            )
            tool, params = contestant.decide(obs)
            assert (tool, params) == (row["tool"], row["params"]), (
                role,
                board,
                frame,
                tool,
                params,
            )
            decisions[frame] = [
                tool,
                params,
                packet["image"],
                packet["recent"],
                packet["held"],
            ]
    if plans:
        result["original_approach"] = original_approach(episode, plans, camera)
    result["timing_pauses"] = pauses
    return result, decisions


def select(scores):
    fresh = ("fresh-a", "fresh-b")
    totals = {
        role: sum(scores[f"{b}-{role}"]["cleared_rows"] for b in fresh)
        for role in ROLES
    }
    reasons = {}
    for role in ("single-timed", "preview-timed"):
        failures = []
        if scores[f"known-{role}"]["cleared_rows"] < 3:
            failures.append("fewer than three verified rows on the known board")
        for b, (_, _, _, seconds) in CASES.items():
            run = scores[f"{b}-{role}"]
            if (
                run["decisions"] != seconds * 5 - 1
                or run["seconds"] != seconds
                or run["missing"]
                or any(run[k] for k in ("errors", "refused", "dropped"))
            ):
                failures.append(f"incomplete delivery on {b}")
            if b in fresh:
                for ref in dict.fromkeys(["single", role.removesuffix("-timed")]):
                    if run["cleared_rows"] < scores[f"{b}-{ref}"]["cleared_rows"]:
                        failures.append(f"fewer verified rows on {b} than {ref}")
        if totals[role] <= totals["single"]:
            failures.append("fresh row total did not beat the release")
        reasons[role] = failures
    eligible = [role for role, why in reasons.items() if not why]
    return dict(
        fresh_rows=totals,
        failed_criteria=reasons,
        qualifying_candidate=max(eligible, key=totals.get) if eligible else None,
    )


def report(books):
    games, controls, plain = {}, {}, {}
    with TemporaryDirectory() as temp:
        for role, book in zip(ROLES, books, strict=True):
            output = Path(temp) / f"{role}.json"
            subprocess.run(
                [
                    sys.executable,
                    __file__,
                    "--role",
                    role,
                    "--output",
                    str(output),
                    str(book),
                ],
                check=True,
            )
            verified = read(output)
            plain[role] = verified["plain_board"]
            for board, (result, actions) in verified["games"].items():
                games[f"{board}-{role}"] = result
                controls[board, role] = {int(k): v for k, v in actions.items()}
    forks = {}
    for board in CASES:
        assert len({games[f"{board}-{r}"]["seed"] for r in ROLES}) == 1
        for parent in ("single", "preview"):
            forks[f"{board}-{parent}"] = first_fork(
                controls[board, parent], controls[board, parent + "-timed"]
            )
    assert len({games[f"{board}-single"]["seed"] for board in CASES}) == 3
    return dict(
        games=games,
        first_different_reply=forks,
        plain_board=plain,
        selection=select(games),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "books", nargs="+", type=Path, help="Frozen notebooks in run_games.ROLES order"
    )
    cli.add_argument("--role", choices=ROLES)
    cli.add_argument(
        "--approach",
        action="store_true",
        help="Reproduce only the original landing analysis",
    )
    cli.add_argument("--output", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.approach:
        digest = read(HERE / "notebooks.json")["preview"]
        with TemporaryDirectory() as scratch:
            extract_participant(args.books[0], Path(scratch), digest)
            sys.path.insert(0, scratch)
            measured, _ = audit_episode("known", "preview", digest)
        result = dict(
            notebook_sha256=digest,
            replayed_decisions=measured["decisions"],
            original_approach=measured["original_approach"],
        )
    elif args.role:
        digest = read(HERE / "notebooks.json")[args.role]
        with TemporaryDirectory() as scratch:
            extract_participant(args.books[0], Path(scratch), digest)
            sys.path.insert(0, scratch)
            if args.role.endswith("-timed"):
                import unittest
                import test_horizontal

                suite = unittest.defaultTestLoader.loadTestsFromModule(test_horizontal)
                assert unittest.TextTestRunner().run(suite).wasSuccessful()
            result = dict(
                games={
                    board: audit_episode(board, args.role, digest) for board in CASES
                },
                plain_board=replay_plain(Path(scratch)),
            )
    else:
        result = report(args.books)
    if args.check:
        assert result == read(
            HERE / ("approach.json" if args.approach else "results.json")
        )
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    elif args.approach:
        print(
            f"Verified the landing plan and {result['replayed_decisions']} original decisions."
        )
    elif not args.role:
        print(json.dumps(result["selection"], indent=2))
