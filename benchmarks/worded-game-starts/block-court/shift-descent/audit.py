"""Reconcile organizer replies with the original adjacent pictures on both boards."""

import argparse
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from run_games import HERE, ORDER

sys.path.insert(0, str(HERE.parent))
from score import Episode, read, read_positions


def retain(runs, labels=ORDER, destination=HERE):
    sys.path.insert(0, str(HERE.parents[2] / "unfamiliar-paddle"))
    from pack import pack

    for label in labels:
        src, dst = runs / label, destination / label
        dst.mkdir(exist_ok=True)
        archive = dst / "game.tar.xz"
        if not archive.exists():
            pack(src, archive)
        practice = read(src / "practice.json")
        with archive.open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        (official,) = read(src / "gga_run_details.json")["per_game_results"]
        receipt = {
            "archive_file": archive.name,
            "archive_sha256": digest,
            "notebook": practice["notebook_sha256"],
            "seed": practice["seed"],
            "cadence": official["cadence_stats"],
            "action_errors": official["action_errors"],
        }
        (dst / "gateway.json").write_text(json.dumps(receipt, indent=2) + "\n")


class Camera:
    def __init__(self, episode, layout):
        self.episode = episode
        x, y, pitch = layout["first_center_and_pitch"]
        self.x = x + np.arange(10) * pitch
        self.y = y + np.arange(20) * pitch
        self.empty = self.sample(min(episode.by_frame))

    def sample(self, frame):
        data = self.episode.images[self.episode.by_frame[frame]]
        with Image.open(BytesIO(data)) as im:
            return np.asarray(im.convert("RGB"), dtype=np.int16)[
                self.y[:, None], self.x
            ]

    def top_piece(self, frame):
        y, x = np.where(np.abs(self.sample(frame) - self.empty).max(axis=2) >= 80)
        ink = set(zip(x.tolist(), y.tolist()))
        # Only read the upper object if a blank row separates it from all other ink.
        for row in range(20):
            if any(py == row for _, py in ink):
                continue
            above = [(px, py) for px, py in ink if py < row]
            if len(above) == 4:
                x0, y0 = map(min, zip(*above))
                shape = sorted((px - x0, py - y0) for px, py in above)
                reached = {above[0]}
                for _ in range(3):
                    reached |= {
                        cell
                        for cell in above
                        if any(
                            abs(cell[0] - px) + abs(cell[1] - py) == 1
                            for px, py in reached
                        )
                    }
                if len(reached) == 4:
                    return {"left": x0, "top": y0, "cells": shape}
        return None


def first_difference(episodes, layout):
    old, new = (episodes[role] for role in ("release", "candidate"))
    for a, b in zip(old.rows, new.rows, strict=True):
        assert a["frame"] == b["frame"] and a["image_sha256"] == b["image_sha256"]
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            break
    else:
        return None
    assert a["tool"] == "press_key" and b["tool"] == "sequence"
    assert a["params"]["key"] in ("ArrowLeft", "ArrowRight")
    frame = a["frame"]
    assert all(old.by_frame[i] == new.by_frame[i] for i in range(1, frame + 1))
    camera = {role: Camera(ep, layout) for role, ep in episodes.items()}
    pictures = []
    for i in range(frame, min(frame + 9, max(old.by_frame) + 1)):
        pos = {role: c.top_piece(i) for role, c in camera.items()}
        pictures.append(
            {
                "frame": i,
                "positions": pos,
                "images": {role: ep.by_frame[i] for role, ep in episodes.items()},
            }
        )
    return {
        "frame": frame,
        "identical_camera_frames": frame,
        "release": a["params"],
        "candidate": b["params"],
        "pictures": pictures,
    }


def measured(ep, layout, folder):
    stats = read_positions(ep, layout)
    receipt = read(folder / "gateway.json")
    cadence = receipt["cadence"]
    assert cadence["replies"] == len(ep.rows)
    assert not any(cadence[k] for k in ("refused", "dropped", "replaced"))
    pairs = [r["frame"] for r in ep.rows if r["tool"] == "sequence"]
    assert not any(ep.practice[k] for k in ("agent_errors", "refused", "dropped"))
    return {
        "seed": stats["seed"],
        "replies": len(ep.rows),
        "missing_frames": ep.missing,
        "paired_requests": len(pairs),
        "placements": stats["placements"],
        "lines": stats["cleared_rows"],
        "unscored_spawns": stats["unscored_spawns"],
        "clear_events": [e for e in stats["locks"] if e["lines"]],
        "first_landing_s": stats["locks"][0]["seconds"] if stats["locks"] else None,
        "last_camera": ep.by_frame[max(ep.by_frame)],
    }


def report():
    ids, layouts = read(HERE / "notebooks.json"), read(HERE.parent / "cameras.json")
    result = {}
    for board in ("a", "c"):
        episodes, games = {}, {}
        layout = dict(
            layouts[board.upper()],
            day="2026-12-24",
            seed_salt="paired-shift-descent-" + board,
        )
        for role, digest in ids.items():
            ep = episodes[role] = Episode(
                HERE / (board + "-" + role), digest, seconds=60
            )
            games[role] = measured(ep, layout, HERE / (board + "-" + role))
        assert games["candidate"]["seed"] == games["release"]["seed"]
        result[board] = {
            "games": games,
            "first_difference": first_difference(episodes, layout),
        }
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--retain",
        type=Path,
        help="Pack original game folders into this benchmark first.",
    )
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.retain:
        retain(args.retain)
    data = json.dumps(report(), indent=2) + "\n"
    if args.check:
        assert data == (HERE / "results.json").read_text()
    else:
        (HERE / "results.json").write_text(data)
