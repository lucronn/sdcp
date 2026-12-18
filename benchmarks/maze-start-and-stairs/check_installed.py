"""Reconcile the selected remote and local notebooks with their fresh, dated practice games."""

import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def matches_stair(turns, reference):
    if len(turns) != len(reference):
        return False
    offset = turns[0]["frame"] - reference[0]["frame"]
    for actual, earlier in zip(turns, reference):
        board = list(earlier["raw"])
        for change in earlier["corrections"]:
            board[change["index"]] = change["value"]
        if actual["frame"] != earlier["frame"] + offset or actual["board"] != "".join(
            board
        ):
            return False
        if any(actual[key] != earlier[key] for key in ("hud", "tool", "params")):
            return False
    for row in turns[1:3]:
        receipt = row["previous"]
        if not (
            receipt["ok"]
            and receipt["tool"] == "press_key"
            and receipt["frame"] == row["frame"]
            and row["frame"] - 4
            < receipt["run_frame"]
            <= receipt["received_frame"]
            <= row["frame"]
        ):
            return False
    return True


def installed(root=HERE):
    ids = json.loads((root / "identity.json").read_bytes())
    outcome = (root / "outcome.json").read_bytes()
    assert json.loads(outcome)["qualified"]
    registries = json.loads((root / "registries.json").read_bytes())
    reference = json.loads(
        gzip.decompress((root / "games/march-trial.json.gz").read_bytes())
    )["turns"]
    entrances = json.loads(outcome)["games"]["march"]["entrances"]
    result = {}
    for host in ("mac", "linux"):
        registry = registries[host]
        assert registry["link"] == "by-sha256/" + ids["candidate"] + ".ipynb"
        assert registry["selected_bytes"] == ids["candidate"]
        proof = registry["receipt"]
        assert proof["host"] == host and proof["previous"] == ids["selected"]
        assert proof["evidence_sha256"] == sha256(outcome).hexdigest()
        assert proof["circuit_turns"] == 296
        assert (
            proof["notebook_sha256"] == ids["candidate"]
            and proof["source_sha256"] == ids["candidate_agent"]
        )
        run = json.loads(
            gzip.decompress(
                (root / "games" / (host + "-installed.json.gz")).read_bytes()
            )
        )
        p, turns = run["practice"], run["turns"]
        assert (
            p["practice_date"] == "2026-03-11"
            and p["game"] == "blarglike"
            and p["game_s"] == 48
        )
        assert (
            p["notebook_sha256"] == ids["candidate"]
            and p["source_sha256"] == ids["candidate_agent"]
        )
        assert (
            p["agent_errors"] == p["refused"] == p["dropped"] == 0
            and p["wall_capped_s"] is None
        )
        frames = [t["frame"] for t in turns]
        assert frames == sorted(set(frames)) and len(frames) == p["steps"]
        assert all(f % 4 == 0 and 0 < f < 960 for f in frames)
        assert (
            turns[0]["frame"] == 4
            and turns[0]["tool"] == "press_key"
            and turns[0]["params"] == {"key": "Space"}
        )
        first = next(t for t in turns if t["params"].get("key", "").startswith("Arrow"))
        after = turns[turns.index(first) + 1]["previous"]
        assert after["tool"] == "press_key" and after["ok"]
        arrivals = []
        for event in entrances:
            if not event.get("arrival"):
                continue
            origin = event["origin"] // 4 - 1
            witness = reference[origin : origin + 4]
            for i, row in enumerate(turns):
                if row["hud"] != witness[0]["hud"]:
                    continue
                window = turns[i : i + 4]
                if matches_stair(window, witness):
                    arrivals.append(
                        dict(
                            start_frame=row["frame"],
                            new_floor=window[-1]["hud"]["floor"],
                            arrival_frame=window[-1]["frame"],
                        )
                    )
        gaps = [
            dict(
                before=a["frame"],
                after=b["frame"],
                relay_ms=a["relay_ms"],
                agent_wall_ms=round(a["agent_wall_ns"] / 1e6, 3),
                agent_cpu_ms=round(a["agent_cpu_ns"] / 1e6, 3),
            )
            for a, b in zip(turns, turns[1:])
            if b["frame"] > a["frame"] + 4
        ]
        result[host] = dict(
            turns=len(frames),
            scheduled=239,
            missing=sorted(set(range(4, 960, 4)) - set(frames)),
            first_arrow=first["frame"],
            gaps=gaps,
            matched_stair_arrivals=arrivals,
            peak=p["displayed_peak"]["score"],
        )
    return result


if __name__ == "__main__":
    print(json.dumps(installed(), indent=2))
