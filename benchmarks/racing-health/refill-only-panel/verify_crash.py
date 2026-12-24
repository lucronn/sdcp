"""Compare the four native filter settings on 820648 and independently replay the additional pair."""

from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_panel import (
    HEALTH,
    HERE,
    PREVIOUS,
    audit_pair,
    one,
    prepare_players,
    read,
    verifier,
)
from native_results import steering


def verify(assets, earlier_assets, package, kit, scratch, *, write=False):
    crash = read(HERE / "crash-archives.json")
    panel = read(HERE / "results.json")["roads"]
    road = crash["road"]
    row = panel[road]
    old = read(PREVIOUS / "native.json")["roads"][road]
    archived = read(PREVIOUS / "archives.json")["groups"][old["selected"]][road]
    current = read(HERE / "archives.json")["groups"][row["selected"]][road]
    assert old["complete"] and row["complete"] and row["seed"] == old["seed"]
    driver = PREVIOUS / "obstacles"
    groups = crash["groups"]
    assert set(groups) in ({"roads"}, {"roads", "repeat"})
    assert all(set(g) == {road} for g in groups.values())
    partial_book = read(PREVIOUS / "split-archives.json")["notebooks"]["obstacles"]
    labels = read(HERE / "crash-labels.json")
    with TemporaryDirectory(dir=scratch) as tmp:
        root = Path(tmp)
        players = prepare_players(
            package, earlier_assets / partial_book["asset"], kit, root, driver=driver
        )
        extra = root / "extra"
        verifier.restore_archives(assets, extra, {"package": {}, "groups": groups})
        for group in groups:
            audit_pair(extra / group / road, road, players, kit, driver, health=HEALTH)
        index = list(read(PREVIOUS / "courses.json")["primary"]).index(road)
        obstacle, seen = one(
            extra,
            road,
            row["seed"],
            index,
            labels,
            players / "trial",
            kit,
            study=driver,
            repeats=groups.get("repeat", {}),
        )
        assert seen == set(labels)
        following = root / "refills"
        combined = root / "combined"
        for folder, source, archive in (
            (following, assets, current),
            (combined, earlier_assets, archived),
        ):
            verifier.restore_archives(
                source, folder, {"package": {}, "groups": {"rows": {road: archive}}}
            )

        def race(folder, role):
            return folder / "rows" / road / (road + "-" + role)

        result = {
            "road": road,
            "seed": row["seed"],
            "obstacle_only": obstacle,
            "combined_vs_refill_steering": steering(
                race(combined, "trial"), race(following, "trial")
            ),
            "combined_archive": archived,
        }
        if obstacle["complete"]:
            a = extra / obstacle["selected"] / road
            result["unfiltered_controls"] = steering(
                race(following, "release"), a / (road + "-release")
            )
            result["combined_vs_obstacle_steering"] = steering(
                race(combined, "trial"), a / (road + "-trial")
            )
    dest = HERE / "crash-comparison.json"
    if write:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(dest)
    print(
        "Rebuilt and checked the obstacle-only pair and compared the earlier native cameras.",
        flush=True,
    )
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("assets", "earlier_assets", "source_package", "kit", "scratch"):
        p.add_argument(n, type=Path)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    verify(
        *(
            getattr(a, n).resolve()
            for n in ("assets", "earlier_assets", "source_package", "kit", "scratch")
        ),
        write=a.write,
    )
