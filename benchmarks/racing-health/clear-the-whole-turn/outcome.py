"""Compare native races, the selected notebook, and the earlier stripe and wider drivers."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "return-reserve"))
from assess import read, save, steering


def measure(root, original):
    prior = HERE.parent / "preserve-stripe-ticks"
    wide = HERE.parent / "keep-turn-direction"
    courses = read(HERE / "courses.json")
    groups = {g: read(HERE / (g + ".json")) for g in courses}
    historical = read(HERE / "earlier-contacts.json")
    current = read(HERE / "native-contacts.json")
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").is_file() else {}
    earlier = {
        name: pair
        for g in ("primary", "unseen")
        for name, pair in read(wide / (g + ".json"))["roads"].items()
    }
    shared = {}
    for name in courses["primary"]:
        prev = read(prior / "primary.json")["roads"][name]
        now = groups["primary"]["roads"][name]
        assert (
            now["release"]["layout"]
            == prev["release"]["layout"]
            == earlier[name]["release"]["layout"]
        )
        old = original / "primary" / name / (name + "-trial")
        new = (
            root
            / ("primary-repeat" if name in repeats.get("primary", []) else "primary")
            / name
            / (name + "-trial")
        )
        track = steering(old, new)
        diff = track["first_different_request"]
        matches = {}
        for key, rows in [("prior", historical[name]), ("current", current[name])]:
            matches[key] = next((e for e in rows["events"] if e["frame"] == diff), None)
        isolated = False
        if all(matches.values()):
            a, b = matches.values()
            isolated = (
                track["picture_at_request"] == [a["picture"], b["picture"]]
                and a["picture"] == b["picture"]
                and a["ordinary"] == b["ordinary"]
                and a["wider"] == b["wider"]
                and a["clear_at_a_cost"]
                and b["clear_at_a_cost"]
                and not a["used_wider"]
                and b["used_wider"]
            )
        shared[name] = dict(
            scores={
                label: dict(
                    best=row["best"],
                    crashes=row["crashes"],
                    first_crash=(row["crash_frames"] or [None])[0],
                )
                for label, row in [
                    ("release", now["release"]),
                    ("wide", earlier[name]["trial"]),
                    ("stripe", prev["trial"]),
                    ("sustained", now["trial"]),
                ]
            },
            vs_stripe=track,
            first_choice_switched_on_identical_pixels=isolated,
        )
    totals = {}
    for key, rows in [("earlier", historical), ("current", current)]:
        events = [(n, e) for n, r in rows.items() for e in r["events"]]
        clear = [(n, e) for n, e in events if e["clear_at_a_cost"]]
        totals[key] = dict(
            programs=len(events),
            costly_clearances=len(clear),
            distinct_pictures=len({e["picture"] for n, e in clear}),
            roads=len({n for n, e in clear}),
            wider_used=sum(e["used_wider"] for n, e in events),
        )
    for g, names in courses.items():
        assert set(groups[g]["roads"]) == set(names) and groups[g]["passed"] == all(
            groups[g]["checks"].values()
        )
        for n in names:
            assert current[n]["decisions"] == groups[g]["roads"][n]["trial"]["controls"]
    package = read(HERE / "package.json")
    assert package["notebook"] == read(HERE / "builds.json")["trial"]["notebook"]
    assert package["installed_tests"] == 765 and len(package["native_helpers"]) == 6
    games = read(HERE / "other-games.json")
    assert (
        games["candidate"] == package["notebook"]
        and sum(r["matching"] for r in games["games"].values()) == 746
    )
    return dict(
        known=shared,
        contacts=totals,
        totals={g: d["totals"] for g, d in groups.items()},
        failed={
            g: [k for k, v in d["checks"].items() if not v] for g, d in groups.items()
        },
        qualifies_for_extended_tests=all(d["passed"] for d in groups.values()),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recordings", type=Path)
    p.add_argument("prior_recordings", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    data = measure(args.recordings.resolve(), args.prior_recordings.resolve())
    if args.check:
        assert data == read(HERE / "outcome.json")
    else:
        save(HERE / "outcome.json", data)
    print({k: v for k, v in data.items() if k != "known"})
