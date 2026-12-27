"""Reconcile the previous boards and the two new dates with the selected notebook."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CONTROLS = HERE.parent / "nearby-exit"
sys.path.insert(0, str(HERE.parent / "flower-detour"))
from compare import move, read, restore_member, verified_game


def game(case, role, cache, config, index):
    day, roles = config["days"][case]
    pin = read(HERE / config[role + "_package"])
    release = read(HERE / config["pins"][role])
    assert all(release[k] == pin[k] for k in ("notebook", "source"))
    card = None
    if role in roles:
        label = f"ubuntu-{case}-{role}"
    else:
        assert role == "parent"
        label = "ubuntu-" + case
        index = read(CONTROLS / "archives.json")
        card = read(CONTROLS / (label + ".json"))["players"][role]
    name = index["pairs"][label]["practice-records.tar.gz"]
    archive = restore_member(name, index, cache)
    return verified_game(archive, role, day, config["seconds"], pin, card)


def compare_board(case, cache, config, index):
    a, opening, left = game(case, "parent", cache, config, index)
    b, second, right = game(case, "trial", cache, config, index)
    assert left["seed"] == right["seed"] and opening == second
    pairs = list(zip(a, b, strict=True))
    assert all(x["frame"] == y["frame"] for x, y in pairs)
    changed = next((i for i, (x, y) in enumerate(pairs) if move(x) != move(y)), None)
    shared = next((i for i, (x, y) in enumerate(pairs) if x["image_sha256"] != y["image_sha256"]), len(a))
    if changed is None:
        assert shared == len(a) and left["peak"] == right["peak"]
        fork = None
    else:
        assert shared > changed
        x, y = pairs[changed]
        fork = dict(frame=x["frame"], seconds=x["seconds"], jpeg=x["image_sha256"],
                    selected=move(x), trial=move(y))
    trace = read(restore_member(f"ubuntu-{case}-trial-trace.json", index, cache))
    assert trace["replayed"] == right["replies"] == len(b)
    for change in trace["changes"]:
        frame = change["frame"]
        row = b[frame // 4 - 1]
        assert frame == row["frame"] and row["key"] == change["chosen"] != change["proposed"]
        assert row["maze_tiles"].index("@") == change["position"]
    return dict(date=config["days"][case][0], selected=left, trial=right, common_pictures=shared,
                first_change=fork, junctions=trace["changes"], delta=right["peak"]["score"] - left["peak"]["score"])


def assess(cache, *, previous_only=False):
    cache.mkdir(parents=True, exist_ok=True)
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    first = read(HERE / "results.json")
    assert first["expand"] and all(first["checks"].values())
    initial = first["games"]
    assert initial["junction"]["notebook"] == read(HERE / "candidate.json")["notebook"]
    assert initial["selected"]["notebook"] == read(HERE / plan["pins"]["parent"])["notebook"]
    previous = ["nov13", "nov18", "nov25"]
    fresh = ["nov27", "nov28"]
    assert set(plan["days"]) == set(previous + fresh)
    cases = previous if previous_only else previous + fresh
    boards = {case: compare_board(case, cache, plan, index) for case in cases}
    deltas = {case: result["delta"] for case, result in boards.items()}
    deltas["nov26"] = first["scores"]["junction"] - first["scores"]["selected"]
    checks = dict(all_six=len(deltas) == 6, no_loss=min(deltas.values()) >= 0,
                  fresh_gain=any(deltas.get(case, 0) > 0 for case in fresh))
    return dict(boards=boards, deltas=deltas, checks=checks, gameplay_passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--previous-only", action="store_true")
    print(json.dumps(assess(**vars(cli.parse_args())), indent=2))
