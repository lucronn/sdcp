"""Match each selected registry entry to the notebook which served a fresh practice game."""

import json
from hashlib import sha256
from pathlib import Path

from check import load

HERE = Path(__file__).resolve().parent


def installed(root):
    ids = load(root / "identity.json")
    decision = load(root / "selection.json")
    assert decision["qualified"] and decision["notebook"] == ids["candidate"]
    evidence = sha256((root / "selection.json").read_bytes()).hexdigest()
    registries = load(root / "registries.json")
    result = {}
    for host in ("mac", "linux"):
        registry = registries[host]
        assert registry["selected_bytes"] == ids["candidate"]
        assert registry["link"] == "by-sha256/" + ids["candidate"] + ".ipynb"
        proof = registry["receipt"]
        assert proof["host"] == host and proof["previous"] == ids["selected"]
        assert (
            proof["notebook_sha256"] == ids["candidate"]
            and proof["source_sha256"] == ids["candidate_agent"]
        )
        assert proof["evidence_sha256"] == evidence and proof["circuit_turns"] == 296
        run = load(root / "games" / (host + "-installed.json.gz"))
        p = run["practice"]
        rows = run["turns"]
        assert (
            p["notebook_sha256"] == ids["candidate"]
            and p["source_sha256"] == ids["candidate_agent"]
        )
        assert (
            p["practice_date"] == "2026-03-11"
            and p["game"] == "blarglike"
            and p["game_s"] == 6
        )
        assert (
            p["wall_capped_s"] is None
            and p["agent_errors"] == p["dropped"] == p["refused"] == 0
        )
        frames = [r["frame"] for r in rows]
        assert frames == sorted(set(frames)) and all(
            f % 4 == 0 and 4 <= f < 120 for f in frames
        )
        assert (
            len(frames) == p["steps"]
            and rows[0]["params"] == {"key": "Space"}
            and rows[0]["tool"] == "press_key"
        )
        arrow = next(r for r in rows if r["params"].get("key", "").startswith("Arrow"))
        following = rows[rows.index(arrow) + 1]["previous"]
        assert (
            following["ok"]
            and following["tool"] == arrow["tool"]
            and not following["error"]
        )
        earlier = load(root / "games" / (host + "-march-trial.json.gz"))["turns"]
        by_frame = {r["frame"]: r for r in earlier}
        matched = sum(
            all(
                r[k] == by_frame[r["frame"]][k]
                for k in ("image_sha256", "tool", "params")
            )
            for r in rows
            if r["frame"] in by_frame
        )
        result[host] = {
            "notebook": ids["candidate"],
            "source": ids["candidate_agent"],
            "turns": len(rows),
            "planned": 29,
            "missing": sorted(set(range(4, 120, 4)) - set(frames)),
            "first_arrow": arrow["frame"],
            "matched_march_pictures_and_moves": matched,
            "peak": p["displayed_peak"]["score"],
        }
    return result


if __name__ == "__main__":
    print(json.dumps(installed(HERE), indent=2))
