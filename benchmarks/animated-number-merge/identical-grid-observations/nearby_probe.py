"""Exploratory local grid search on a frozen participant. Only the probe process uses it."""

import json
from pathlib import Path
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "repeated-faces"))
from measure import one


def test(package, kit, camera, mode):
    modules = (
        package / "installed"
        if (package / "installed").exists()
        else package / "source"
    )
    sys.path[:0] = [str(modules), str(kit)]
    import agent

    original = agent.SlidingPuzzle.observed_board
    counts = {"tries": 0, "local": 0, "accepted": 0}

    def nearby(player, image, now):
        anchor = player.confirmed_geometry
        if (
            player.geometry is not None
            or anchor is None
            or player.pending_recovery is not None
            or not isinstance(image, Image.Image)
        ):
            return original(player, image, now)
        counts["tries"] += 1
        at_old = agent.sliding_board(image, anchor)
        if at_old is None:
            return original(player, image, now)
        x, y, dx, dy, _ = anchor
        # Even crop coordinates retain the 2x BOX sampling lattice.
        box = (
            max(0, 2 * int((x - 0.72 * dx) / 2)),
            max(0, 2 * int((y - 0.72 * dy) / 2)),
            min(image.width, 2 * round((x + 3.72 * dx) / 2)),
            min(image.height, 2 * round((y + 3.72 * dy) / 2)),
        )
        counts["local"] += 1
        result = agent.sliding_geometry(image.crop(box))
        if result is not None:
            u, v, *extent = result
            absolute = (u + box[0], v + box[1], *extent)
            at_current = agent.sliding_board(image, absolute)
            if at_current == at_old:
                counts["accepted"] += 1
                player.geometry = player.confirmed_geometry = absolute
                return at_current
        return original(player, image, now)

    if mode == "local":
        agent.SlidingPuzzle.observed_board = nearby
    elif mode != "selected":
        raise ValueError(mode)
    report = one(package, kit, camera)
    report["probe"] = counts
    return report


if __name__ == "__main__":
    package, kit, camera, mode = sys.argv[1:]
    print(json.dumps(test(Path(package), Path(kit), Path(camera), mode)))
