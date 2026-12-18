"""Check every scheduled turn in the Linux circuit and one-minute CaveBots control for issue 22."""

import json
from pathlib import Path
from practice_grid import decision_grid
from verify import gaps, load

HERE = Path(__file__).resolve().parent


def check():
    f = json.loads((HERE / "foundation.json").read_bytes())
    expected = {
        "linux-four": (
            {"off_line", "blarglike", "cavebots", "asteroid_capitalist"},
            30,
        ),
        "linux-cave-minute": ({"cavebots"}, 60),
    }
    out = {}
    for tag, (names, seconds) in expected.items():
        r = load(HERE / "games" / (tag + ".json.gz"))
        assert r["notebook"] == f["notebook"] and set(r["games"]) == names
        assert {row["game_id"] for row in r["parquet"]} == names
        episodes = {}
        for name, v in r["games"].items():
            e, turns = v["receipt"], v["turns"]
            assert (
                e["practice_date"] == "2026-03-11"
                and e["game"] == name
                and e["game_s"] == seconds
            )
            assert e["gateway_row"] in r["parquet"] and len(turns) == e["steps"]
            frames = [t["frame"] for t in turns]
            all_frames = set(range(4, seconds * 20, 4))
            assert frames == sorted(set(frames)) and all_frames.issuperset(frames)
            assert all(
                t["fps"] == 20
                and t["grid_frames"] == 4
                and t["seconds"] == t["frame"] / 20
                for t in turns
            )
            assert e["decision_grid"] == decision_grid(turns)
            detail = gaps(turns)
            missing = sorted(all_frames - set(frames))
            bookends = [f for f in missing if f < frames[0] or f > frames[-1]]
            assert len(bookends) + sum(detail["missed_points"].values()) == len(missing)
            clean = (
                not missing
                and not any(
                    e[k]
                    for k in ("agent_errors", "refused", "dropped", "wall_capped_s")
                )
                and all(t["participant_ok"] for t in turns)
            )
            episodes[name] = dict(
                delivered=len(turns),
                scheduled=len(all_frames),
                missing=missing,
                outside_observed_window=bookends,
                refused=e["refused"],
                dropped=e["dropped"],
                agent_errors=e["agent_errors"],
                clean=clean,
                **detail,
            )
        out[tag] = episodes
    games = [v for episodes in out.values() for v in episodes.values()]
    return dict(
        qualified=all(g["clean"] for g in games),
        delivered=sum(g["delivered"] for g in games),
        scheduled=sum(g["scheduled"] for g in games),
        runs=out,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
