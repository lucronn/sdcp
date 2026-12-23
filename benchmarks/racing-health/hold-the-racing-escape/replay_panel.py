"""Replay the frozen camera driver on 27 completed recordings from the selected notebook."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import sys
from experiment import HERE, PINS, read


def measure(paired, earlier, root, kit):
    ids = read(HERE / "builds.json")
    prior = read(PINS / "results.json")["fresh"]["roads"]
    descent = read(HERE.parent / "before-the-descent/results.json")
    groups = [
        ("paired", paired, "release", prior),
        (
            "descent",
            earlier,
            "trial",
            {**descent["primary"]["roads"], **descent["unseen"]["roads"]},
        ),
    ]
    jobs = []
    for study, base, role, roads in groups:
        for name, v in roads.items():
            options = [base / batch / name for batch in ("repeat", "roads")]
            folder = next(
                f
                for f in options
                if (f / (role + "-audit.json")).exists()
                and read(f / (role + "-audit.json"))["complete"]
            )
            race = folder / (name + "-" + role)
            assert (
                read(race / "practice.json")["notebook_sha256"]
                == ids["selected-target"]["notebook"]
            )
            assert read(folder / (role + "-audit.json"))["layout"] == v[role]["layout"]
            jobs.append((study + "/" + name, v["seed"], race))
    assert len({s for _, s, _ in jobs}) == len(jobs) == 27

    def replay(job):
        key, seed, race = job
        info = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    HERE / "compare.py",
                    "camera-target",
                    race,
                    root / "pins/camera-target/player",
                    kit,
                ]
            )
        )
        assert info["turns"] == 599
        return key, {
            "seed": seed,
            "decisions": info["turns"],
            "changes": info["changes"],
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(replay, jobs))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("paired", "earlier", "root", "kit"):
        p.add_argument(name, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = measure(
        *(getattr(a, n).resolve() for n in ("paired", "earlier", "root", "kit"))
    )
    dest = HERE / "archived-panel.json"
    if a.check:
        assert result == read(dest)
    else:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    print({v["seed"]: len(v["changes"]) for v in result.values() if v["changes"]})
