"""Compare the faster notebook's native game records to the original camera driver's races."""

import json
import sys
from argparse import ArgumentParser
from pathlib import Path
from experiment import HERE, PRIOR, SPEED_ROADS, read
from score import inspect_race, steering


def groups(case):
    yield "speed"
    path = HERE / "speed-repeats.json"
    if path.exists() and case in read(path):
        yield "speed-repeat"


def measure(root, kit):
    sys.path[:0] = [str(root / "speed-pins/original/player"), str(kit)]
    import agent
    from race_score import read_race_score

    ids = read(HERE / "speed-builds.json")
    labels = {**read(PRIOR / "labels.json"), **read(HERE / "labels.json")}
    baseline = read(PRIOR / "results.json")
    out = {}
    for case, (road, seed) in SPEED_ROADS.items():
        parent = case.replace("ranked-", "camera-")
        old = root / "camera-original" / parent / (road + "-player")
        assert (
            read(old / "practice.json")["notebook_sha256"]
            == ids["original"]["notebook"]
        )
        expected = baseline["attempts"][baseline["selected"][parent]]
        attempts = {}
        for group in groups(case):
            folder = root / group / case
            host = read(folder / "host.json")
            assert (
                host["case"],
                host["os"],
                host["machine"],
                host["stage"]["verified_files"],
            ) == (case, "Linux", "x86_64", 102)
            assert read(folder / "builds.json") == {"player": ids["ranked"]}
            row = inspect_race(
                folder,
                "player",
                ids["ranked"],
                labels,
                agent,
                read_race_score,
                road=road,
                seed=seed,
            )
            same = steering(old, folder / (road + "-player"))
            row["camera_comparison"] = same
            row["reproduced"] = (
                row["complete"]
                and same["matched_prior_requests"] == 599
                and same["matched_prior_pictures"] == 2396
                and all(
                    row[k] == expected[k]
                    for k in (
                        "crash_frames",
                        "cards",
                        "best",
                        "total",
                        "final",
                        "layout",
                    )
                )
            )
            attempts[group] = row
        out[case] = {
            "seed": seed,
            "attempts": attempts,
            "selected": group,
            "reproduced": row["reproduced"],
        }
    return {"roads": out, "reproduced": all(r["reproduced"] for r in out.values())}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("kit", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = measure(a.root.resolve(), a.kit.resolve())
    dest = HERE / "native-speed.json"
    if a.check:
        assert read(dest) == data
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    for case, r in data["roads"].items():
        row = r["attempts"][r["selected"]]
        print(
            case, r["reproduced"], row["best"], row["cards"], row["camera_comparison"]
        )
