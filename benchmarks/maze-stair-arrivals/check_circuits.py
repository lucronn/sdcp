"""Count every scheduled decision in a normal four-game tournament notebook smoke run."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

GAMES = {"blarglike", "off_line", "asteroid_capitalist", "cavebots"}
HERE = Path(__file__).resolve().parent


def verify(file, identity):
    c = json.loads(gzip.decompress(file.read_bytes()))
    assert (
        c["notebook"] == identity["candidate"]
        and c["agent"] == identity["candidate_agent"]
    )
    assert (
        set(c["games"]) == GAMES and {row["game_id"] for row in c["parquet"]} == GAMES
    )
    games = {}
    for name, case in c["games"].items():
        r = case["receipt"]
        turns = case["turns"]
        assert (
            r["game"] == name
            and r["gateway_row"] in c["parquet"]
            and r["steps"] == len(turns)
        )
        frames = [row["frame"] for row in turns]
        assert frames == sorted(set(frames)) and all(
            f % 4 == 0 and 4 <= f < 300 for f in frames
        )
        for row in turns:
            assert (
                len(row["sha256"]) == 64
                and row["agent_wall_ns"] >= 0
                and row["relay_ms"] >= 0
            )
        expected = set(range(4, 300, 4))
        missing = sorted(expected - set(frames))
        assert (
            not r["wall_capped_s"] and r["game_s"] == 15 and missing == case["missing"]
        )
        games[name] = dict(
            turns=len(turns),
            missing=missing,
            refused=r["refused"],
            dropped=r["dropped"],
            agent_errors=r["agent_errors"],
        )
    clean = all(
        not (g["missing"] or g["dropped"] or g["refused"] or g["agent_errors"])
        for g in games.values()
    )
    return dict(
        notebook=c["notebook"],
        source=c["agent"],
        journal=sha256(file.read_bytes()).hexdigest(),
        decision_count=sum(g["turns"] for g in games.values()),
        scheduled=296,
        clean=clean,
        games=games,
    )


if __name__ == "__main__":
    identity = json.loads((HERE / "identity.json").read_bytes())
    files = sorted((HERE / "circuits").glob("*.json.gz"))
    circuits = {p.name.removesuffix(".json.gz"): verify(p, identity) for p in files}
    assert set(circuits) == {"linux-staged", "mac-staged"}
    suites = json.loads((HERE / "suites.json").read_bytes())
    for host in ("linux", "mac"):
        suite = suites[host]
        assert (
            suite["exit"] == 0
            and suite["tests"] > 0
            and suite["source"] == identity["candidate_agent"]
        )
    selection = json.loads((HERE / "selection.json").read_bytes())
    holdout = json.loads((HERE / "holdout.json").read_bytes())
    assert holdout["development_qualified"] and holdout["holdout_qualified"]
    assert not all(run["clean"] for run in circuits.values())
    assert (
        selection["decision"] == "retain_selected"
        and selection["trial"] == identity["candidate"]
    )
    for host in ("linux", "mac"):
        registry = selection["registries"][host]
        assert (
            registry["notebook"] == identity["selected"]
            and registry["agent"] == identity["selected_agent"]
        )
        assert registry["target"] == "by-sha256/" + identity["selected"] + ".ipynb"
    print(json.dumps(circuits, indent=2))
