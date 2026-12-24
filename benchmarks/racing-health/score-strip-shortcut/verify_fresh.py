"""Rebuild both notebooks and independently replay the registered two-minute races."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path[:0] = [str(HEALTH / "stable-racing-edges")]
from verify_native import audit_pair, replay, verifier
from native_results import cards, inspect_race, read, steering


def measure(assets, kit, scratch):
    stages = read(
        HEALTH.parent / "submission-output/public-roster/hosted-linux/inputs.json"
    )
    for name, expected in stages["files"].items():
        with (kit / name).open("rb") as source:
            assert file_digest(source, "sha256").hexdigest() == expected
    manifest = read(HERE / "archives.json")
    schedule = read(HERE / "courses.json")["unseen"]
    builds = read(HERE / "builds.json")
    labels = read(HERE / "score-labels.json")
    seen = set()
    assert set(manifest["groups"]["roads"]) == set(schedule)
    assert set(manifest["groups"].get("repeat", {})) <= set(schedule)
    rows = {}
    with TemporaryDirectory(dir=scratch) as temporary:
        root = Path(temporary)
        working = root / "rebuilt"
        manifest_packages = {"package": manifest["package"], "groups": {}}
        verifier.restore_archives(assets, working, manifest_packages)
        candidate = replay(assets, working, kit, manifest_packages, study=HERE)
        sys.path[:0] = [str(candidate), str(kit)]
        import agent
        from race_score import read_race_score

        assert Path(agent.__file__).resolve() == (candidate / "agent.py").resolve()
        for index, (road, seed) in enumerate(schedule.items()):
            groups = {
                g: {road: entries[road]}
                for g, entries in manifest["groups"].items()
                if g in ("roads", "repeat") and road in entries
            }
            order = ["trial", "release"] if index % 2 == 0 else ["release", "trial"]
            with TemporaryDirectory(dir=root) as local:
                folder = Path(local) / "captures"
                verifier.restore_archives(
                    assets, folder, {"groups": groups, "package": {}}
                )
                attempts = {}
                for group in ("roads", "repeat"):
                    if group not in groups:
                        continue
                    pair = folder / group / road
                    host = read(pair / "host.json")
                    assert (host["os"], host["machine"], host["order"]) == (
                        "Linux",
                        "x86_64",
                        order,
                    )
                    assert host["stage"]["verified_files"] == len(stages["files"])
                    assert host["stage"]["notebook"] == builds["release"]["notebook"]
                    audit_pair(pair, road, candidate.parent, kit, HERE)
                    attempts[group] = {
                        role: inspect_race(
                            pair,
                            role,
                            identity,
                            labels,
                            agent,
                            read_race_score,
                            road=road,
                            seed=seed,
                        )
                        for role, identity in builds.items()
                    }
                    for role in builds:
                        seen.update(
                            c["score_crop"]
                            for c, _ in cards(pair / (road + "-" + role))
                        )
                first_complete = all(r["complete"] for r in attempts["roads"].values())
                assert ("repeat" in attempts) == (not first_complete)
                selected = "roads" if first_complete else "repeat"
                selected_pair = attempts[selected]
                assert (
                    selected_pair["release"]["layout"]
                    == selected_pair["trial"]["layout"]
                )
                complete = all(r["complete"] for r in selected_pair.values())
                row = {
                    "seed": seed,
                    "attempts": attempts,
                    "selected": selected,
                    "complete": complete,
                }
                if complete:
                    pair = folder / selected / road
                    row["comparison"] = steering(
                        pair / (road + "-release"), pair / (road + "-trial")
                    )
                rows[road] = row
                print("Replayed the original inputs and measured", road, flush=True)
    assert seen == set(labels)
    return {"roads": rows}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("assets", "kit", "scratch"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = measure(args.assets.resolve(), args.kit.resolve(), args.scratch.resolve())
    output = HERE / "fresh-roads.json"
    if args.write:
        output.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(output)
