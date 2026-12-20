"""Replay the original 108-skip run and test the pictured separation."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY.parent / "rotation/placement-cost"))
from replay import KEYS, load_module, patch, players

sys.path.insert(0, str(STUDY.parent))
from check_games import contents


def check():
    identity = json.loads((HERE / "identity.json").read_bytes())
    archive = contents(STUDY / "confirmed/mac-candidate.tar.xz")
    issued = list(map(json.loads, archive["turns.jsonl"].splitlines()))
    frames = json.loads(archive["pictures.json"])
    controls = frames[0]["info"]
    with players(), TemporaryDirectory() as tmp:
        root = Path(tmp)
        path = root / "falling_blocks.py"
        path.write_bytes((STUDY.parent / path.name).read_bytes())
        patch(root, STUDY.parent / "rotation/rotation.patch")
        patch(root, STUDY / "confirmed/double-descent.patch")
        assert sha256(path.read_bytes()).hexdigest() == identity["stall_module"]
        previous = load_module("stall_baseline", path).BlockPlayer(KEYS)
        patch(root, HERE / "recover-pile.patch")
        assert sha256(path.read_bytes()).hexdigest() == identity["candidate_module"]
        module = load_module("recover_landed_piece", path)
        candidate = module.BlockPlayer(KEYS)
        difference = None
        waits = []
        for turn, frame in zip(issued, frames, strict=True):
            picture = archive["pictures/" + frame["image"] + ".jpg"]
            assert sha256(picture).hexdigest() == frame["image"] == turn["image_sha256"]
            obs = SimpleNamespace(
                frame=turn["frame"],
                image=picture,
                info=controls,
                held=frame["held"],
                elapsed_s=turn["seconds"],
                last_action=turn["previous"],
            )
            before = previous.previous_cells
            known = previous.pile
            old = previous.decide(obs)
            assert old == (turn["tool"], turn["params"])
            if 2076 <= obs.frame <= 2504:
                assert old == ("skip", {})
                waits.append(obs.frame)
            if difference is not None:
                continue
            actual = candidate.decide(obs)
            if actual == old:
                continue
            assert (
                obs.frame == 2080
                and old == ("skip", {})
                and actual == ("press_key", {"key": "ArrowUp"})
            )
            grid = previous.grid
            rgb = np.asarray(Image.open(BytesIO(picture)).convert("RGB"))
            centers = rgb[grid.ys[:, None], grid.xs]
            now = previous.previous_cells
            h = len(grid.ys)
            settled = module.newly_settled(before, now, known, centers, h)
            assert settled and candidate.pile == known | settled
            moving = now - known - settled
            earlier = before - known - settled
            assert {(x, y + 1) for x, y in earlier} == moving

            def rejected(a, b, p, c=centers):
                assert module.newly_settled(a, b, p, c, h) is None

            rejected(None, now, known)
            rejected(now, now, known)
            rejected(before, now - {next(iter(moving))}, known)
            rejected(before, (now - moving) | {(x + 1, y) for x, y in moving}, known)
            known_cell = next(iter(known))
            rejected(before, now - {known_cell}, known)
            supporting = {(x, y + 1) for x, y in settled} & known
            assert supporting
            rejected(before - supporting, now - supporting, known - supporting)
            bad = centers.copy()
            x, y = next(iter(settled))
            bad[y, x] = 255 - bad[y, x]
            rejected(before, now, known, bad)
            assert all(max(y for _, y in moving) < sy for _, sy in settled)
            difference = dict(
                frame=obs.frame,
                previous=old,
                candidate=actual,
                picture=frame["image"],
                known_pile_cells=len(known),
                newly_fixed=sorted(settled),
                earlier_piece=sorted(earlier),
                current_piece=sorted(moving),
                supporting_cells=sorted(supporting),
            )
        assert difference is not None and len(waits) == 108
        return dict(
            replayed_original=len(issued),
            skips=len(waits),
            first_skip=waits[0],
            last_skip=waits[-1],
            first_recovery=difference,
        )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
