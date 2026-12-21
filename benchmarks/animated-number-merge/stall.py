"""Try both notebook readers on the six original pictures around the stall."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def trace(modules):
    sys.path.insert(0, str(modules.resolve()))
    import agent

    player = agent.SlidingPuzzle(agent.ARROWS)
    evidence = []
    for file in sorted((HERE / "stall-pictures").glob("*.jpg")):
        frame = int(file.stem)
        image = agent.game_thumbnail(file.read_bytes(), 512)
        action, params = player.decide(image, frame / 20)
        evidence.append(
            {
                "frame": frame,
                "action": action,
                "key": params.get("key"),
                "grid": player.geometry,
            }
        )
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modules", type=Path)
    parser.add_argument("--check", choices=("installed", "recovery"))
    args = parser.parse_args()
    result = trace(args.modules)
    if args.check:
        assert [r["frame"] for r in result] == list(range(1408, 1432, 4))
        keys = [
            "ArrowLeft",
            None,
            None,
            None,
            "ArrowLeft" if args.check == "recovery" else None,
            None,
        ]
        assert [r["key"] for r in result] == keys
        assert result[2]["grid"] is None
    print(json.dumps(result, indent=2))
