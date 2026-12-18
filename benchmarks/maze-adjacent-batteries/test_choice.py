"""Exercise guarded choices using the real public floor-six example and hostile board boundaries."""
import gzip
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def check(project, trial, public):
    sys.path[:0] = [str(trial), str(project)]
    import agent
    rows = map(json.loads, gzip.decompress((public / "2026-03-11/selected/turns.jsonl.gz").read_bytes()).splitlines())
    row = next(t for t in rows if t["frame"] == 1132)
    cells, hud = row["observed_board"], row["observed_counters"]
    p, stairs, key = cells.index("@"), cells.index(">"), row["params"]["key"]
    obs = SimpleNamespace(last_action=row["previous"], frame=row["frame"])
    choose = agent.adjacent_charge_choice
    assert key == "ArrowUp" and choose(cells, p, stairs, hud, key, obs) == "ArrowRight"
    assert cells[p+1] == "b" and cells[p-30] == "."
    for bad in ({}, {"ok": False, "frame": obs.frame}, dict(obs.last_action, dropped=["x"]),
                dict(obs.last_action, notice="restart"), dict(obs.last_action, error="missing"),
                dict(obs.last_action, replaced=True), dict(obs.last_action, frame=obs.frame-4)):
        assert choose(cells, p, stairs, hud, key, SimpleNamespace(frame=obs.frame, last_action=bad)) == key
    for altered in (dict(hud, battery=45), dict(hud, battery=0), dict(hud, floor=None),
                    dict(hud, score=-1), dict(hud, battery=False), {}):
        assert choose(cells, p, stairs, altered, key, obs) == key
    for mark in ("f", "b", ">", "#"):
        altered = list(cells)
        altered[p-30] = mark
        assert choose(altered, p, stairs, hud, key, obs) == key
    for mark in (".", "#"):
        altered = list(cells)
        altered[p+1] = mark
        assert choose(altered, p, stairs, hud, key, obs) == key
    # The original arrow at the right map edge cannot wrap to a pickup in the next row.
    edge = list("#" * 600)
    edge[59], edge[60], edge[29], edge[28] = "@", "b", ".", ">"
    assert choose(edge, 59, 28, hud, "ArrowUp", obs) == "ArrowUp"
    print("Checked the archived alternate arrow, ceiling, depletion, invalid receipts, direct pickups, stairs, walls and map edge.")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
