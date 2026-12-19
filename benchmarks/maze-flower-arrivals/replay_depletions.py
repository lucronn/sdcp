"""Replay the same frozen memory with and without organizer pictures at depletion."""

import gzip
import json
from pathlib import Path
import sys
from replay import participant, replay_turns

HERE = Path(__file__).resolve().parent


def measure(runtime, parent, inputs):
    factory = participant(runtime)
    recovered = json.loads(inputs.read_bytes())
    report = {}
    for day, records in recovered.items():
        with gzip.open(parent / day / "run.json.gz") as source:
            original = json.load(source)["turns"]

        def replay(add, stop=None):
            items = {r["frame"]: r for r in records if r["frame"] in add}
            rows = []
            for r in original:
                if r["frame"] in items:
                    data = items[r["frame"]]
                    assert (
                        not r.get("maze_tiles") and r["image_sha256"] == data["picture"]
                    )
                    r = dict(r, maze_tiles=data["tiles"], hud=data["hud"])
                rows.append(r)
            decisions, memory = replay_turns(factory, rows, stop=stop)
            return [d["frame"] for d in decisions], memory.reserves.target

        all_frames = {r["frame"] for r in records}
        complete, _ = replay(all_frames)
        ordinary, _ = replay(set())
        result = dict(
            decisions=len(original),
            restored_frames=sorted(all_frames),
            ledger_only_offers=ordinary,
            restored_offers=complete,
        )
        if day == "april":
            before, plain = replay(set(), stop=8760)
            after, reserve = replay(all_frames, stop=8760)
            single, single_reserve = replay({6824}, stop=8760)
            without, missing_reserve = replay(all_frames - {6824}, stop=8760)
            assert before == without == [8760] and after == single == []
            assert plain is missing_reserve is None and reserve == single_reserve == 31
            result["fork"] = dict(
                frame=8760,
                single_required_frame=6824,
                motion_ledger_reserve=plain,
                restored_reserve=reserve,
            )
        report[day] = result
    return report


if __name__ == "__main__":
    print(json.dumps(measure(*(Path(v).resolve() for v in sys.argv[1:])), indent=2))
