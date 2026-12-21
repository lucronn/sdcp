"""Reread original lock pictures, next spawns and frozen contestant decisions."""

import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
import lzma
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
import polars as pl
import tarfile

from run_pairs import CASES, HERE, ORDER

sys.path.insert(0, str(HERE.parent))
from score import Episode, read, read_positions
from plain_board import replay as replay_plain


def extract_participant(book, root, expected):
    raw = book.read_bytes()
    assert sha256(raw).hexdigest() == expected
    for cell in json.loads(raw)["cells"]:
        lines = cell["source"]
        if lines and lines[0].startswith("%%writefile "):
            name = lines[0].split()[1]
            assert Path(name).suffix == ".py" and Path(name).name == name
            (root / name).write_text("".join(lines[1:]))


def shape_id(cells):
    """Identify rotations while keeping mirrored tetrominoes distinct."""
    options = []
    for _ in range(4):
        x0, y0 = map(min, zip(*cells))
        options.append(tuple(sorted((x - x0, y - y0) for x, y in cells)))
        cells = [(y, -x) for x, y in cells]
    return min(options)


def spawns(episode, locks, centers):
    x, y, pitch = centers
    xs, ys = x + np.arange(10) * pitch, y + np.arange(5) * pitch

    def top(key):
        with Image.open(BytesIO(episode.images[key])) as image:
            return np.asarray(image.convert("RGB"), dtype=np.int16)[ys[:, None], xs]

    empty = top(episode.frames[0][1])
    shapes = {}
    for event in locks:
        iy, ix = np.where(np.abs(top(event["after"]) - empty).max(axis=2) >= 80)
        # A high pile could intrude into the five sampled rows. Leave it unscored.
        if len(ix) == 4:
            shapes[event["frame"]] = shape_id(list(zip(ix.tolist(), iy.tolist())))
    return shapes


def replay_choices(episode):
    import agent
    import falling_blocks

    contestant = agent.UnfamiliarGame()
    planner = falling_blocks.placement
    calls = []
    frame = None
    inspected_fork = False

    def projected(piece, pile, width, height, preview, plan):
        turns, left = plan
        shape = falling_blocks.rotations(falling_blocks.normalize(piece))[turns]
        drop = falling_blocks.landed(
            pile, shape, left, min(y for _, y in piece), height
        )
        placed = pile | drop
        full = {y for y in range(height) if all((x, y) in placed for x in range(width))}
        after = {
            (x, y + sum(line > y for line in full)) for x, y in placed if y not in full
        }
        options = []
        for orientation in falling_blocks.rotations(preview):
            for x in range(width - max(dx for dx, _ in orientation)):
                next_drop = falling_blocks.landed(after, orientation, x, 0, height)
                if next_drop:
                    combined = after | next_drop
                    value = falling_blocks.evaluate(combined, width, height)
                    lines = sum(
                        all((col, y) in combined for col in range(width))
                        for y in range(height)
                    )
                    options.append((value, lines))
        best = max(value for value, _ in options)
        packed = falling_blocks.columns_after(placed, width, height)
        assert (
            abs(best - falling_blocks.following_value(packed, preview, height)) < 1e-7
        )
        return dict(
            current_rows=len(full),
            best_next_rows=sorted({n for v, n in options if v == best}),
            current_value=round(falling_blocks.evaluate(placed, width, height), 3),
            next_value=round(best, 3),
        )

    def witnessed(piece, pile, width, height, preview=None):
        nonlocal inspected_fork
        plan = planner(piece, pile, width, height, preview)
        if preview is not None:
            prior = planner(piece, pile, width, height)
            event = dict(
                frame=frame, preview=shape_id(preview), plan=plan, single=prior
            )
            if plan != prior and not inspected_fork:
                event["projection"] = {
                    key: projected(piece, pile, width, height, preview, choice)
                    for key, choice in (("single", prior), ("two_piece", plan))
                }
                inspected_fork = True
            calls.append(event)
        return plan

    with patch.object(falling_blocks, "placement", witnessed):
        for row, packet in zip(episode.rows, episode.packets, strict=True):
            frame = packet["frame"]
            obs = SimpleNamespace(
                image=episode.images[packet["image"]],
                frame=frame,
                elapsed_s=packet["seconds"],
                last_action=row["previous"],
                info=episode.packets[0]["info"],
                held=packet["held"],
                frames=[(t, episode.images[k]) for t, k in packet["recent"]],
            )
            tool, params = contestant.decide(obs)
            assert (tool, params) == (row["tool"], row["params"]), (
                frame,
                tool,
                params,
                row,
            )
    return calls


def compare_forecasts(episode, stats, camera):
    calls = replay_choices(episode)
    actual = spawns(episode, stats["locks"], camera["first_center_and_pitch"])
    evidence, start = [], 0
    boundaries = sorted(
        {v["frame"] for v in stats["locks"]} | set(stats["unscored_spawns"])
    )
    for tick in boundaries:
        group = [c for c in calls if start <= c["frame"] < tick]
        expected = actual.get(tick)
        matches = [c["preview"] == expected for c in group] if expected else []
        evidence.append(
            dict(
                spawn_frame=tick,
                observed=expected,
                planner_reads=len(group),
                first_used=group[0]["frame"] if group else None,
                forecast_shapes=sorted({c["preview"] for c in group}),
                agrees=all(matches) if matches else None,
            )
        )
        start = tick
    changed = [c for c in calls if c["plan"] != c["single"]]
    return dict(
        replayed=len(episode.rows),
        reads=len(calls),
        changed_plans=len(changed),
        first_changed=changed[0] if changed else None,
        correct=sum(v["agrees"] is True for v in evidence),
        wrong=sum(v["agrees"] is False for v in evidence),
        unfinished_reads=sum(c["frame"] >= start for c in calls),
        events=evidence,
    )


def score(board, role, ids):
    folder = HERE / f"{board}-{role}"
    episode = Episode(folder, ids[role], seconds=60)
    day, salt, viewport = CASES[board]
    camera = {
        **read(HERE.parent / "cameras.json")["A" if board == "first" else "C"],
        "day": day,
        "seed_salt": salt,
    }
    result = read_positions(episode, camera)
    assert result["viewport"] == viewport
    receipt = read(folder / "gateway.json")
    archive_name = receipt.get("archive_file", "game.tar.gz")
    if archive_name.endswith(".xz"):
        with lzma.open(folder / archive_name, "rb") as stream:
            assert (
                file_digest(stream, "sha256").hexdigest()
                == receipt["uncompressed_tar_sha256"]
            )
    with tarfile.open(folder / archive_name) as archive:
        table = pl.read_parquet(
            BytesIO(archive.extractfile("submission.parquet").read())
        )
        assert table.to_dicts() == [episode.practice["gateway_row"]]
    result.update(
        original_score=episode.practice["raw_score"],
        parquet=table.to_dicts(),
        first_picture=episode.frames[0][1],
        game_s=episode.practice["game_s"],
        errors=episode.practice["agent_errors"],
        drops=episode.practice["dropped"],
        refused=episode.practice["refused"],
    )
    result.pop("shifts")
    if role == "trial":
        result["forecast"] = compare_forecasts(episode, result, camera)
    decisions = {
        r["frame"]: (r["tool"], r["params"], p["image"], p["recent"], p["held"])
        for r, p in zip(episode.rows, episode.packets, strict=True)
    }
    return result, decisions


def first_fork(parent, trial):
    matched_actions = matching_recent = 0
    for frame in sorted(parent.keys() | trial.keys()):
        a, b = parent.get(frame), trial.get(frame)
        if a is None or b is None or a[:2] != b[:2]:
            return dict(
                frame=frame,
                seconds=frame / 20,
                preceding_actions=matched_actions,
                preceding_matching_picture_packets=matching_recent,
                parent=a[:3] if a else None,
                trial=b[:3] if b else None,
                same_four_pictures=bool(a and b and a[3] == b[3]),
                same_held_input=bool(a and b and a[4] == b[4]),
            )
        matched_actions += 1
        matching_recent += a[3] == b[3]
    return dict(
        frame=None,
        preceding_actions=matched_actions,
        preceding_matching_picture_packets=matching_recent,
    )


def main(notebook):
    ids = read(HERE / "identity.json")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        extract_participant(notebook, root, ids["trial"])
        sys.path.insert(0, str(root))
        assert (
            sha256((root / "falling_blocks.py").read_bytes()).hexdigest()
            == ids["trial_source"]
        )
        tests = unittest.defaultTestLoader.discover(
            str(HERE), pattern="test_preview.py"
        )
        if not unittest.TextTestRunner().run(tests).wasSuccessful():
            raise RuntimeError("Preview unit tests failed")
        plain = replay_plain(root)
        earlier = read(HERE.parent / "plain-board.json")["fit"]
        for field in ("decisions", "controls_sha256", "archive_sha256", "tools"):
            assert plain[field] == earlier[field], field
        rows, decisions = {}, {}
        for board, role in ORDER:
            key = f"{board}-{role}"
            rows[key], decisions[key] = score(board, role, ids)
    pairs = []
    for board in CASES:
        a, b = (rows[f"{board}-{r}"] for r in ("parent", "trial"))
        assert (a["seed"], a["first_picture"]) == (b["seed"], b["first_picture"])
        pairs.append((a, b))
    assert pairs[0][0]["seed"] != pairs[1][0]["seed"]
    totals = {
        role: sum(rows[f"{k}-{role}"]["cleared_rows"] for k in CASES)
        for role in ("parent", "trial")
    }
    gates = dict(
        more_total_lines=totals["trial"] > totals["parent"],
        protects_each_board=all(
            b["cleared_rows"] >= a["cleared_rows"] for a, b in pairs
        ),
        two_complete_clean_trials=all(
            b["game_s"] == 60
            and b["decisions"] == 299
            and not any((b["errors"], b["drops"], b["refused"], b["missing"]))
            for _, b in pairs
        ),
        correct_forecasts_on_both=all(
            b["forecast"]["correct"] and not b["forecast"]["wrong"] for _, b in pairs
        ),
    )
    return {
        "games": rows,
        "first_different_reply": {
            k: first_fork(decisions[k + "-parent"], decisions[k + "-trial"])
            for k in CASES
        },
        "plain_board": plain,
        "total_rows": totals,
        "criteria": gates,
        "advances": all(gates.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("notebook", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = main(args.notebook)
    data = json.dumps(result, indent=2) + "\n"
    if args.check:
        assert data == (HERE / "results.json").read_text()
    else:
        (HERE / "results.json").write_text(data)
    print(
        json.dumps(
            {
                "rows": result["total_rows"],
                "criteria": result["criteria"],
                "advances": result["advances"],
            }
        )
    )
