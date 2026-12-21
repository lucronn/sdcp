"""Apply the previously published five-picture rule to the two matched Breakout games."""

import argparse
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "block-court/breakout"
sys.path.insert(0, str(ORIGINAL))
from contacts import Episode, measure, read

CASES = {
    "A": ((1024, 768), "2026-12-21", None),
    "B": ((1088, 768), "2026-12-20", "paddle-rails-dec20"),
    "C": ((960, 768), "2026-12-19", "paddle-at-the-wall-dec19"),
    "D": ((1152, 768), "2026-12-18", "paddle-inside-court-dec18"),
}
EDITIONS = {
    HERE: (("A", "B"), "trial"),
    HERE / "at-the-wall": (("A", "B", "C"), "guard"),
    HERE / "enclosed-paddle": (("A", "B", "C", "D"), "court"),
}


class Court(Episode):
    def __init__(self, folder, notebook, layout, *, case=None):
        super().__init__(folder, notebook)
        self.viewport, day, salt = CASES[layout] if case is None else case
        info = self.packets[0]["info"]
        assert (info["width"], info["height"]) == self.viewport
        assert (
            self.practice["practice_date"] == day
            and self.practice.get("practice_seed_salt") == salt
        )
        assert not {"title", "game_id", "genre"}.intersection(info)
        self.offset = (self.viewport[0] - 1024) // 2
        self.opening = self.by_frame[1]
        opening = np.asarray(self.image(self.opening))
        # Verify both continuous dark side rails and their lighter neighbors
        # across the open floor before using the original referee coordinates.
        for x, outside, inside in ((294, 277, 315), (730, 748, 710)):
            ys = [265, 285, 320, 350, 375, 400]
            assert opening[ys, x].max() < 95
            assert opening[ys, outside].min() > 130 and opening[ys, inside].min() > 130

    def image(self, key):
        with Image.open(BytesIO(self.images[key])) as frame:
            assert frame.size == self.viewport
            return frame.crop((self.offset, 0, self.offset + 1024, 768)).convert("RGB")


def episode(layout, role, study=HERE):
    ids = read(study / "identity.json")
    if role == "installed":
        folder = {
            "A": ORIGINAL,
            "B": HERE / "B-installed",
            "C": HERE / "at-the-wall/C-installed",
            "D": HERE / "enclosed-paddle/D-installed",
        }[layout]
    else:
        folder = study / (layout + "-" + EDITIONS[study][1])
    return Court(folder, ids["parent" if role == "installed" else "candidate"], layout)


def wall_and_lives(game):
    # Use the same three interior samples per brick as the opening experiment.
    xs = np.array([338, 408, 478, 548, 618, 686])
    ys = np.array([173, 187, 201, 215, 229])
    wall = np.asarray(game.image(game.opening), dtype=np.int16)[ys[:, None], xs]
    assert (np.ptp(wall, axis=2) >= 60).all()

    @lru_cache(maxsize=None)
    def sample_picture(key):
        screen = np.asarray(game.image(key), dtype=np.int16)
        mask = np.ones((5, 6), dtype=bool)
        for offset in (-9, 0, 9):
            sample = screen[ys[:, None], xs + offset]
            mask &= (np.ptp(sample, axis=2) < 40) & (
                np.abs(sample - wall).max(axis=2) >= 40
            )
        hud = screen[np.array([65, 67, 69])[:, None], [394, 420, 446]]
        present = (
            ((hud[:, :, 0] - hud[:, :, 1] > 45) & (hud[:, :, 0] - hud[:, :, 2] > 95))
            .all(axis=0)
            .tolist()
        )
        assert present == sorted(present, reverse=True)
        return mask, sum(present)

    peak, first = 0, None
    icons = []
    increases = []
    for frame in sorted(game.by_frame):
        ticks = range(frame - 3, frame + 1)
        if not all(t in game.by_frame for t in ticks):
            continue
        recent = [sample_picture(game.by_frame[t]) for t in ticks]
        count = int(np.logical_and.reduce([mask for mask, _ in recent]).sum())
        values = {value for _, value in recent}
        if len(values) == 1 and (not icons or icons[-1]["count"] != recent[-1][1]):
            icons.append(
                dict(seconds=frame / 20, count=recent[-1][1], jpeg=game.by_frame[frame])
            )
        if 0 < count < 30:
            if count > peak:
                peak = count
                increases.append(
                    dict(frame=frame, count=count, jpeg=game.by_frame[frame])
                )
            if first is None:
                first = frame / 20
    assert icons and icons[0]["count"] == 3
    return dict(
        first_confirmed_loss_s=first, peak_confirmed_missing=peak, increases=increases
    ), icons


def score(game):
    result = measure(game)
    bricks, icons = wall_and_lives(game)
    result.update(
        viewport=list(game.viewport),
        opening=game.opening,
        camera_x_offset=game.offset,
        returns=sum(e["kind"] == "return" for e in result["events"]),
        misses=sum(e["kind"] == "miss" for e in result["events"]),
        bricks=bricks,
        spare_paddle_icons=icons,
    )
    return result


def report(study=HERE):
    results = {}
    layouts, _ = EDITIONS[study]
    for layout in layouts:
        pair = {
            role: score(episode(layout, role, study)) for role in ("installed", "trial")
        }
        before, after = pair["installed"], pair["trial"]
        assert before["seed"] == after["seed"] and before["opening"] == after["opening"]
        pair["qualifies"] = (
            after["returns"] >= max(4, before["returns"] + 2)
            and after["misses"] <= before["misses"]
            and before["decisions"] == after["decisions"] == 149
            and not before["missing_decision_frames"]
            and not after["missing_decision_frames"]
        )
        results[layout] = pair
    assert (
        results["A"]["installed"]["events"]
        == read(ORIGINAL / "contacts.json")["selected"]["events"]
    )
    for field in ("seed", "opening"):
        assert len({r["installed"][field] for r in results.values()}) == len(layouts)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--study", choices=["at-the-wall", "enclosed-paddle"])
    args = parser.parse_args()
    study = HERE / args.study if args.study else HERE
    value = report(study)
    if args.check and value != read(study / "outcomes.json"):
        raise SystemExit("Archived game results differ from the published scorecards")
    print(json.dumps(value, indent=2))
