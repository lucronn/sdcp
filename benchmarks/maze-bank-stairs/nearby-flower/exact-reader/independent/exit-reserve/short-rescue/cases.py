"""Run the four archived decisions through the new notebook's real rescue guard."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay_prefix import load_player


def check(book=None, official=None, runtime=None):
    if book is None:
        import policy_rule as agent
    else:
        identity = json.loads((HERE / "identity.json").read_bytes())
        assert sha256(book.read_bytes()).hexdigest() == identity["candidate"]
        agent = load_player(book, official, runtime)
    examples = json.loads((HERE.parent / "chase-survey.json").read_bytes())["games"]
    mac = HERE.parents[1] / "mac"
    references = {
        "2026-11-11": mac / "november-selected.tar.xz",
        "2026-06-15": mac / "june-selected.tar.xz",
        "2026-07-23": HERE.parents[5] / "maze-flower-on-battery-route/current-notebook/mac/2026-07-23-selected.tar.xz",
    }
    result = []
    for day, archive in references.items():
        assert sha256(archive.read_bytes()).hexdigest() == examples[day]["archive_sha256"]
        with tarfile.open(archive) as tape:
            rows = {r["frame"]:r for r in map(json.loads, tape.extractfile("turns.jsonl"))}
        for case in examples[day]["cases"]:
            row = rows[case["frame"]]
            assert row["image_sha256"] == case["picture"]
            grid, charge = list(row["maze_tiles"]), row["hud"]["battery"]
            at, stairs = grid.index("@"), grid.index(">")
            walls = tuple(c == "#" for c in grid)
            batteries = tuple(i for i,c in enumerate(grid) if c == "b")
            reserve, first, refill = agent.dungeon_charge_plan(walls,batteries,at,stairs,charge)
            rescue = agent.rescue_flower(grid,at,stairs,charge,{},minimum_chance=.55)
            expected = rescue if case["model"]["allow"] else first
            assert rescue == row["key"] and first == case["model"]["exit_arrow"]
            def choose(cells, horizon):
                return agent.viable_rescue_step(cells,walls,batteries,at,stairs,charge,reserve,first,rescue,
                                               catch_horizon=horizon)
            horizon = 3 if refill is None else 2
            chosen = choose(grid,horizon)
            assert chosen == expected and choose(grid,0) == first
            unknown = grid.copy()
            unknown[next(i for i,c in enumerate(grid) if c=="." and
                         abs(i%30-at%30)+abs(i//30-at//30)>10)] = "?"
            assert choose(unknown,horizon) == first
            result.append(dict(day=day,floor=case["floor"],frame=case["frame"],picture=case["picture"],
                               horizon=horizon,previous=first,actual=chosen,unknown_tile=first))
    assert len(result) == 4
    return result


if __name__ == "__main__":
    print(json.dumps(check(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
