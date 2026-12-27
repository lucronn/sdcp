"""Reconcile the previous boards and the two new dates with the selected notebook."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CONTROLS = HERE.parent / "nearby-exit"
sys.path.insert(0, str(HERE.parent / "flower-detour"))
from compare import load_game, move, nutrients_by_floor, read, restore_member, verified_game
from check import repeated_arrows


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


def same_picture_choice(left, right):
    """Find the latest unique arrow choice on an identical screen at different times."""
    def choices(rows):
        pictures = {}
        for row in rows:
            if row.get("key") and row.get("hud") and row.get("maze_tiles"):
                pictures.setdefault(row["image_sha256"], []).append(row)
        return {digest: hits[0] for digest, hits in pictures.items() if len(hits) == 1}

    earlier, trial = choices(left), choices(right)
    end = left[-1]["frame"] + 4

    def command(row):
        return dict(frame=row["frame"], seconds=row["seconds"], key=row["key"],
                    remaining_s=(end - row["frame"]) / row["fps"])

    for image, b in reversed(trial.items()):
        a = earlier.get(image)
        if not a or a["frame"] == b["frame"] or a["key"] == b["key"]:
            continue
        if a["hud"] == b["hud"] and a["maze_tiles"] == b["maze_tiles"]:
            return dict(jpeg=image, hud=a["hud"], selected=command(a), trial=command(b))
    return None


def empty_battery_restarts(rows):
    return [dict(frame=r["frame"], seconds=r["seconds"], jpeg=r["image_sha256"], **r["hud"])
            for r in rows if r.get("key") == "r" and (r.get("hud") or {}).get("battery") == 0]


def compare_board(day, selected, trial, trace):
    a, opening, left = selected
    b, second, right = trial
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
    assert trace["replayed"] == right["replies"] == len(b)
    for change in trace["changes"]:
        frame = change["frame"]
        row = b[frame // 4 - 1]
        assert frame == row["frame"] and row["key"] == change["chosen"] != change["proposed"]
        assert row["maze_tiles"].index("@") == change["position"]
        assert row["seconds"] == change["seconds"] and row["hud"]["floor"] == change["floor"]
        assert row["hud"]["battery"] == change["charge"]
    return dict(date=day, selected=left, trial=right, common_pictures=shared,
                repeat_commands=dict(selected=len(repeated_arrows(a)), trial=len(repeated_arrows(b))),
                restarts=dict(selected=empty_battery_restarts(a), trial=empty_battery_restarts(b)),
                same_picture_choice=same_picture_choice(a, b),
                nutrients=nutrients_by_floor(a, b, trial_label="trial"),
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
    boards = {}
    for case in cases:
        selected = game(case, "parent", cache, plan, index)
        trial = game(case, "trial", cache, plan, index)
        trace = read(restore_member(f"ubuntu-{case}-trial-trace.json", index, cache))
        boards[case] = compare_board(plan["days"][case][0], selected, trial, trace)

    # The two November 26 releases use the same archive filename.
    selected = load_game(CONTROLS, "ubuntu", cache / "selected", "parent")
    trial = load_game(HERE, "ubuntu", cache / "junction")
    for card, name in ((selected[2], "selected"), (trial[2], "junction")):
        assert all(initial[name][key] == value for key, value in card.items())
    day = read(HERE / "study.json")["days"]["nov26"][0]
    boards["nov26"] = compare_board(day, selected, trial, read(HERE / "trace.json"))
    boards = dict(sorted(boards.items()))
    deltas = {case: result["delta"] for case, result in boards.items()}
    checks = dict(all_six=len(deltas) == 6, no_loss=min(deltas.values()) >= 0,
                  fresh_gain=any(deltas.get(case, 0) > 0 for case in fresh))
    games = [result[role] for result in boards.values() for role in ("selected", "trial")]
    coverage = {key: sum(g[key] for g in games) for key in ("replies", "receipts")}
    return dict(boards=boards, deltas=deltas, coverage=coverage, checks=checks, gameplay_passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--previous-only", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    print(json.dumps(assess(**vars(cli.parse_args())), indent=2))
