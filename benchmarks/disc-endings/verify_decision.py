"""Recompute all seven final margins from the shared decision photograph."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def read(path):
    return json.loads(path.read_bytes())


def verify(prior, revised, analysis, benchmarks):
    folder = benchmarks / "disc-captures"
    sys.path.insert(0, str(folder))
    from turning import exact

    judge = run_path(str(benchmarks / "disc-placement/assess.py"))
    cards = [read(path / "result.json") for path in (prior, revised)]
    decision = read(analysis / "decision.json")
    assert all(card["passed"] and card["terminal"] for card in cards)
    assert cards[0]["notebook"] == decision["parent"]
    assert cards[0]["seed"] == cards[1]["seed"]
    shared = []
    played = []
    for root, card in zip((prior, revised), cards, strict=True):
        log = read(root / "game/pictures.json")
        packet, = (p for p in log if p["frame"] == decision["frame"])
        key = packet["image"]
        raw = (root / "game/pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        assert judge["cells"](raw, card["review_grid"]) == decision["board"]
        shared.append(key)
        choice, = (t for t in card["history"] if t.get("request") == packet["frame"])
        assert choice["side"] == "B"
        played.append(choice["cell"])
    assert shared[0] == shared[1]
    scores = {}
    for cell, child in judge["moves"](decision["board"], "B").items():
        score, _, _ = exact(child, "W")
        if score is None:
            raise ValueError("The independent analysis exhausted its work limit")
        scores[cell] = score
    assert scores == {int(k): v for k, v in decision["scores"].items()}
    assert played[0] == decision["cell"]
    assert [i for i, margin in scores.items() if margin > 0] == [played[1]]
    return dict(image=shared[0], frame=decision["frame"], choices=played,
                best_play=[scores[i] for i in played], actual=[c["margin"] for c in cards],
                scores=scores)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("prior", "revised", "analysis", "benchmarks"):
        cli.add_argument(name, type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
