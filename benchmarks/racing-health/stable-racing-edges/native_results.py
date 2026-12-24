"""Measure the two frozen notebooks on freshly played, independently audited Linux races."""

import json
import sys
from argparse import ArgumentParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "shorter-sideways-driver"
sys.path.insert(0, str(HERE.parent / "sideways-before-up"))
from portable_results import ROLES, cards, fingerprint, inspect_race, read, steering


def one(root, road, seed, index, labels, candidate, kit, *, study=HERE, repeats=None):
    sys.path[:0] = [str(candidate), str(kit)]
    import agent
    from race_score import read_race_score
    from hashlib import sha256

    builds = read(study / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["trial"]["agent"]
    )
    repeated = road in (read(HERE / "repeats.json") if repeats is None else repeats)
    attempts = {}
    used = set()
    for group in ["roads", "repeat"] if repeated else ["roads"]:
        folder = root / group / road
        host = read(folder / "host.json")
        order = ["trial", "release"] if index % 2 == 0 else ["release", "trial"]
        assert (host["os"], host["machine"], host["order"]) == (
            "Linux",
            "x86_64",
            order,
        )
        assert (
            host["stage"]["verified_files"] == 102
            and host["stage"]["notebook"] == builds["release"]["notebook"]
        )
        pair = {}
        for role in ROLES:
            pair[role] = inspect_race(
                folder,
                role,
                builds[role],
                labels,
                agent,
                read_race_score,
                road=road,
                seed=seed,
            )
            used.update(c["score_crop"] for c, _ in cards(folder / (road + "-" + role)))
        assert pair["release"]["layout"] == pair["trial"]["layout"]
        attempts[group] = pair
    if repeated:
        assert not all(attempts["roads"][s]["complete"] for s in ROLES)
    complete = all(pair[s]["complete"] for s in ROLES)
    row = {"seed": seed, "attempts": attempts, "selected": group, "complete": complete}
    if complete:
        old, new = [folder / (road + "-" + s) for s in ROLES]
        row["between_drivers"] = steering(old, new)
        previous = read(PREVIOUS / "results.json")["roads"][road]
        actual = fingerprint(old)
        row["baseline_repeated_pictures"] = (
            actual["camera"] == previous["predicted_path"]["actual"]["camera"]
        )
        row["baseline_repeated_controls"] = (
            actual["program"] == previous["predicted_path"]["actual"]["program"]
        )
        pinned = previous["attempts"][previous["selected"]]["release"]
        row["current_contest"] = {
            "best": pinned["best"],
            "crashes": len(pinned["cards"]),
        }
    return row, used


def summarize(roads):
    counts = {}
    losses = []
    winners = []
    keep = True
    complete = all(r["complete"] for r in roads.values())
    for role in ROLES:
        pairs = [
            r["attempts"][r["selected"]][role] for r in roads.values() if r["complete"]
        ]
        counts[role] = {
            "best": sum(p["best"] for p in pairs),
            "crashes": sum(len(p["cards"]) for p in pairs),
            "courses": len(pairs),
        }
    for n, r in roads.items():
        if not r["complete"]:
            continue
        p = r["attempts"][r["selected"]]
        if p["trial"]["best"] < p["release"]["best"]:
            losses.append(n)
        if p["trial"]["best"] > p["release"]["best"]:
            winners.append(n)
        old = r["current_contest"]
        if not old["crashes"] and (
            p["trial"]["best"] < old["best"] or p["trial"]["cards"]
        ):
            keep = False
    return {
        "roads": roads,
        "complete": complete,
        "totals_on_complete": counts,
        "higher_than_two_tick": winners,
        "lower_than_two_tick": losses,
        "retained_current_clean_courses": bool(complete and keep),
    }


def measure(root, candidate, kit):
    labels = read(HERE / "score-labels.json")
    seen = set()
    roads = {}
    for i, (n, seed) in enumerate(read(HERE / "courses.json")["primary"].items()):
        roads[n], keys = one(root, n, seed, i, labels, candidate, kit)
        seen.update(keys)
    assert seen == set(labels)
    return summarize(roads)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("root", "candidate", "kit"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = measure(a.root.resolve(), a.candidate.resolve(), a.kit.resolve())
    dest = HERE / "native.json"
    if a.check:
        assert result == read(dest)
    else:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["complete"],
        result["totals_on_complete"],
        result["higher_than_two_tick"],
        result["lower_than_two_tick"],
    )
