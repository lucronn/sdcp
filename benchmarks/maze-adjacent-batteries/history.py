"""Apply the staged choice to the recorded before-move view, keeping its counterfactual distinct."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import sys


def compare(agent, row):
    cells = row.get("observed_board") or row.get("maze_tiles") or ""
    hud = row.get("observed_counters") or row.get("hud") or {}
    key = row["params"].get("key")
    if (key not in agent.DUNGEON_KEYS or cells.count("@") != 1 or cells.count(">") != 1
            or not 1 <= hud.get("battery", 0) <= 44 or hud.get("score") != hud.get("floor", -1)*hud.get("nutrients", -1)):
        return
    player, stairs = cells.index("@"), cells.index(">")
    neighbors = {k: player+o for k, o in zip(agent.DUNGEON_KEYS, (-30, 30, -1, 1))
                 if 0 <= player+o < len(cells) and abs((player+o)%30-player%30) <= 1}
    if key not in neighbors or cells[neighbors[key]] != "." or not any(cells[p] == "b" for p in neighbors.values()):
        return
    obs = SimpleNamespace(frame=row["frame"], last_action=row["previous"])
    chosen = agent.adjacent_charge_choice(cells, player, stairs, hud, key, obs)
    return dict(frame=row["frame"], picture=row["image_sha256"], original=key, trial=chosen, hud=hud)


def record(project, source, public, output):
    sys.path[:0] = [str(source), str(project)]
    import agent
    reports = {}
    for date in ("2026-03-11", "2026-03-12"):
        ledger = public / date / "selected/turns.jsonl.gz"
        rows = [json.loads(l) for l in gzip.decompress(ledger.read_bytes()).splitlines()]
        results = []
        for row in rows:
            case = compare(agent, row)
            if case:
                results.append(case)
        reports[date] = dict(ledger_sha256=sha256(ledger.read_bytes()).hexdigest(), cases=results)
    output.write_text(json.dumps(reports, indent=2) + "\n")


if __name__ == "__main__":
    record(*map(Path, sys.argv[1:]))
