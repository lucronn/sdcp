"""Score the eight fresh native pairs and apply the published selection rule."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from experiment import FRESH, HEALTH, HERE, course, read
from score import cards, inspect_race, steering


def prior_layouts():
    known = set()

    def visit(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if (
                    key in ("layout", "layout_sha256")
                    and isinstance(value, str)
                    and len(value) == 64
                ):
                    known.add(value)
                elif isinstance(value, (dict, list)):
                    visit(value)
        elif isinstance(obj, list):
            for item in obj:
                visit(item)

    for file in HEALTH.rglob("results.json"):
        if file.parent != HERE:
            visit(read(file))
    return known


def groups(case):
    yield "fresh"
    if (HERE / "fresh-repeats.json").exists() and case in read(
        HERE / "fresh-repeats.json"
    ):
        yield "fresh-repeat"


def measure_pair(root, road, ids, labels, agent, read_score):
    selected = {}
    attempts = {}
    directories = {}
    used = set()
    for role in ("selected", "camera"):
        case = role + "-" + road
        _, seed = course(case)
        for group in groups(case):
            folder = root / group / case
            host = read(folder / "host.json")
            assert (
                host["case"],
                host["os"],
                host["machine"],
                host["stage"]["verified_files"],
            ) == (case, "Linux", "x86_64", 102)
            assert host["stage"]["notebook"] == ids["selected-target"]["notebook"]
            assert ids[case] == ids[role + "-target"] and read(
                folder / "builds.json"
            ) == {"player": ids[case]}
            row = inspect_race(
                folder,
                "player",
                ids[case],
                labels,
                agent,
                read_score,
                road=road,
                seed=seed,
            )
            key = group + "/" + case
            attempts[key] = row
            selected[role] = key
            directories[role] = folder / (road + "-player")
            used.update(c["score_crop"] for c, _ in cards(directories[role]))
    one, two = [attempts[selected[role]] for role in ("selected", "camera")]
    assert one["layout"] == two["layout"]
    comparison = steering(directories["selected"], directories["camera"])
    return {
        "seed": FRESH[road],
        "layout": one["layout"],
        "attempts": attempts,
        "selected": selected,
        "complete": one["complete"] and two["complete"],
        "comparison": comparison,
        "selected_best": one["best"],
        "candidate_best": two["best"],
        "selected_crashes": len(one["cards"]),
        "candidate_crashes": len(two["cards"]),
    }, used


def summarize(rows):
    historical = prior_layouts()
    assert (
        len(rows) == 8
        and len({r["layout"] for r in rows.values()}) == 8
        and not historical.intersection(r["layout"] for r in rows.values())
    )
    total = {
        k: sum(r[k] for r in rows.values())
        for k in (
            "selected_best",
            "candidate_best",
            "selected_crashes",
            "candidate_crashes",
        )
    }
    complete = all(r["complete"] for r in rows.values())
    clean = all(
        r["candidate_crashes"] == 0 and r["candidate_best"] >= r["selected_best"]
        for r in rows.values()
        if not r["selected_crashes"]
    )
    improved = [
        r["seed"] for r in rows.values() if r["candidate_best"] > r["selected_best"]
    ]
    lower = [
        r["seed"] for r in rows.values() if r["candidate_best"] < r["selected_best"]
    ]
    qualifies = bool(
        complete
        and clean
        and improved
        and total["candidate_best"] > total["selected_best"]
        and total["candidate_crashes"] <= total["selected_crashes"]
    )
    return {
        "roads": rows,
        "complete": complete,
        "previous_clean_preserved": clean,
        "better": improved,
        "lower": lower,
        "totals": total,
        "fresh_qualification": qualifies,
    }


def readers(root, kit):
    player = root / "pins/selected-target/player"
    sys.path[:0] = [str(player), str(kit)]
    import agent
    from race_score import read_race_score

    ids = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == ids["selected-target"]["agent"]
    )
    return ids, read(HERE / "fresh-labels.json"), agent, read_race_score


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    root = a.root.resolve()
    args = readers(root, a.kit.resolve())
    rows = {}
    used = set()
    for road in FRESH:
        row, keys = measure_pair(root, road, *args)
        rows[road] = row
        used.update(keys)
    assert used == set(args[1])
    report = summarize(rows)
    if a.check:
        assert report == read(HERE / "fresh.json")
    else:
        (HERE / "fresh.json").write_text(json.dumps(report, indent=2) + "\n")
    print({k: v for k, v in report.items() if k != "roads"})
