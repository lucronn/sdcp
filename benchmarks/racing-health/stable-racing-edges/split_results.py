"""Rebuild and score the independent obstacle-only and refill-only notebooks on road 242189."""

import json
import shutil
import subprocess
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sideways-before-up"))
from verify_archives import verifier
from restore_descent import audit_pair, rebuild
from native_results import ROLES, cards, fingerprint, inspect_race, read, steering

MODES = ("obstacles", "refills")


def measure(mode, root, players, kit, labels):
    sys.path[:0] = [str((players / "release").resolve()), str(kit)]
    import agent
    from race_score import read_race_score

    study = HERE / mode
    [road] = read(study / "courses.json")["primary"]
    seed = read(study / "courses.json")["primary"][road]
    ids = read(study / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids["release"]["agent"]
    )
    rows = {}
    seen = set()
    for g in read(HERE / "split-archives.json")["groups"][mode]:
        folder = root / g / road
        host = read(folder / "host.json")
        assert (
            host["os"],
            host["machine"],
            host["order"],
            host["stage"]["verified_files"],
            host["stage"]["notebook"],
        ) == ("Linux", "x86_64", ["trial", "release"], 102, ids["release"]["notebook"])
        pair = {}
        for role in ROLES:
            pair[role] = inspect_race(
                folder,
                role,
                ids[role],
                labels,
                agent,
                read_race_score,
                road=road,
                seed=seed,
            )
            seen.update(c["score_crop"] for c, _ in cards(folder / (road + "-" + role)))
        assert pair["trial"]["layout"] == pair["release"]["layout"]
        rows[g] = pair
    chosen = "repeat" if "repeat" in rows else "first"
    assert (chosen == "repeat") == (
        not all(v["complete"] for v in rows["first"].values())
    )
    pair = rows[chosen]
    complete = all(v["complete"] for v in pair.values())
    result = {"seed": seed, "selected": chosen, "complete": complete, "attempts": rows}
    if complete:
        old, new = [root / chosen / road / (road + "-" + r) for r in ROLES]
        result["between_drivers"] = steering(old, new)
        result["control_fingerprint"] = fingerprint(old)
        result["trial_fingerprint"] = fingerprint(new)
    return result, seen


def verify(assets, base_players, kit, scratch, *, check):
    manifests = read(HERE / "split-archives.json")
    source = base_players / "release"
    labels = read(HERE / "split-labels.json")
    seen = set()
    results = {}
    for mode in MODES:
        study = HERE / mode
        ids = read(study / "builds.json")
        with TemporaryDirectory(dir=scratch) as d:
            out = Path(d)
            players = out / "players"
            players.mkdir()
            (players / "release").symlink_to(source, target_is_directory=True)
            candidate = players / "trial"
            shutil.copytree(
                source, candidate, ignore=shutil.ignore_patterns("__pycache__", "*.so")
            )
            subprocess.run(
                ["patch", "-p1", "-i", study / "planner.patch"],
                cwd=candidate,
                check=True,
            )
            book = players / "trial.ipynb"
            rebuild(
                candidate,
                book,
                ids["trial"],
                read(HERE / "package.json")["native_helpers"],
            )
            published = assets / manifests["notebooks"][mode]["asset"]
            assert book.read_bytes() == published.read_bytes()
            assert (
                sha256(book.read_bytes()).hexdigest()
                == manifests["notebooks"][mode]["sha256"]
            )
            groups = manifests["groups"][mode]
            capture = out / "captures"
            verifier.restore_archives(
                assets, capture, {"package": {}, "groups": groups}
            )
            for g, entries in groups.items():
                for road in entries:
                    audit_pair(
                        capture / g / road,
                        road,
                        players,
                        kit,
                        study,
                        health=HERE.parent,
                    )
            results[mode], used = measure(mode, capture, players, kit, labels)
            seen.update(used)
            result = results[mode]
            if result["complete"]:
                [road] = read(study / "courses.json")["primary"]
                original = read(HERE / "native.json")["roads"][road]["selected"]
                original_archive = read(HERE / "archives.json")["groups"][original][
                    road
                ]
                combined = out / "combined"
                verifier.restore_archives(
                    assets,
                    combined,
                    {"package": {}, "groups": {original: {road: original_archive}}},
                )
                original_pair = combined / original / road
                split_pair = capture / result["selected"] / road
                result["across_runs"] = {
                    "two_unfiltered_controls": steering(
                        original_pair / (road + "-release"),
                        split_pair / (road + "-release"),
                    ),
                    "both_filters_vs_one": steering(
                        original_pair / (road + "-trial"),
                        split_pair / (road + "-trial"),
                    ),
                }
        print("Rebuilt and audited", mode, flush=True)
    assert seen == set(labels)
    dest = HERE / "split-results.json"
    if check:
        assert read(dest) == results
    else:
        dest.write_text(json.dumps(results, indent=2) + "\n")
    return results


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("assets", "base_players", "kit", "scratch"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    verify(
        *(
            getattr(a, n).resolve()
            for n in ("assets", "base_players", "kit", "scratch")
        ),
        check=a.check,
    )
