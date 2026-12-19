"""Test two real blocked openings and remove the evidence for each line in turn."""
import json
from pathlib import Path
import sys
from types import ModuleType

import numpy as np

from split_lines import PREVIOUS, module_source

sys.path.insert(0, str(PREVIOUS))
from regression import check as check_animation, revised, source


def load_trial():
    trial = ModuleType("split_line_trial")
    exec(compile(module_source(), "tile_toggle.py", "exec"), trial.__dict__)
    return trial


def check():
    previous, new = revised(), load_trial()
    animation = check_animation(new)
    assert animation == json.loads((PREVIOUS / "regression.json").read_bytes())
    output = {}
    for tag in ("known5", "fresh5"):
        rows = list(source(PREVIOUS / tag))
        pictures = {r["image"]: image for image, _, r in rows}
        assert len(pictures) == 1 and len(rows) == 14
        digest, image = next(iter(pictures.items()))
        gray = np.asarray(image.convert("L"), dtype=np.int16)
        assert previous._read_layout(gray) is None
        xs, ys, _, _ = new._read_layout(gray)
        assert len(xs) == len(ys) == 6
        assert np.diff(xs).tolist() == np.diff(ys).tolist() == [48] * 5
        # Derive the interrupted column from the actual crop. The unaffected
        # lines have just one connected group when crossings are bridged.
        interruptions = []
        for x in xs[1:-1]:
            stripe = gray[:, x]
            ink = np.minimum(abs(stripe - gray[:, x-2]), abs(stripe - gray[:, x+2])) >= 22
            marks = np.flatnonzero(ink)
            pieces = np.split(marks, np.flatnonzero(np.diff(marks) > 6) + 1)
            long = [part for part in pieces if len(part) > 40]
            if len(long) == 2:
                interruptions.append((x, long))
        (col, (upper, lower)), = interruptions
        start, top_end = int(upper[0]), int(upper[-1])
        bottom_start, end = int(lower[0]), int(lower[-1])
        def erased(y1, y2):
            cut = gray.copy()
            cut[y1:y2, col-2:col+3] = cut[y1:y2, col-4:col-3]
            return cut
        shifted = erased(start, top_end+1)
        shifted[start:top_end+1, col+7:col+12] = gray[start:top_end+1, col-2:col+3]
        broken = {
            "upper_missing": erased(start, top_end+1),
            "lower_missing": erased(bottom_start, end+1),
            "both_missing": erased(start, end+1),
            "upper_shifted": shifted,
            "large_middle_gap": erased(top_end-20, bottom_start+20),
        }
        for name, test in broken.items():
            assert new._read_layout(test) is None, (tag, name)
        assert new._read_layout(gray.T)[:2] == (ys, xs)
        contestant = new.TogglePuzzle(True)
        opening_actions = [contestant.decide(im, obs) for im, obs, _ in rows[:2]]
        assert [a[0] for a in opening_actions] == ["skip", "click"]
        output[tag] = {
            "opening_jpeg": digest, "blocked_observations": len(rows), "column": col,
            "upper_visible": [start, top_end], "lower_visible": [bottom_start, end],
            "missing_between": bottom_start - top_end - 1, "negative_controls": list(broken),
            "first_click": opening_actions[-1][1],
        }
    return output


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
