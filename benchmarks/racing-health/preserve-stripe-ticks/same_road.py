"""Find where the stripe rule first changed the earlier wider driver's actual history."""

import argparse
from bisect import bisect_right
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "return-reserve"))
from assess import read, save, steering


def compare(originals, current):
    decisions = read(HERE / "stripe-decisions.json")
    prior = HERE.parent / "keep-turn-direction"
    prev_build, new_build = [
        read(folder / "builds.json")["trial"] for folder in (prior, HERE)
    ]
    old_choices = read(prior / "pictured-turns.json")
    repeats = (
        read(HERE / "repeats.json").get("primary", [])
        if (HERE / "repeats.json").exists()
        else []
    )
    source_groups = read(prior / "courses.json")
    new_results = read(HERE / "primary.json")
    data = {}
    for road in ("open6", "timing3", "order4"):
        (group,) = [g for g, names in source_groups.items() if road in names]
        earlier = originals / group / road / (road + "-trial")
        new = (
            current
            / ("primary-repeat" if road in repeats else "primary")
            / road
            / (road + "-trial")
        )
        assert (
            read(earlier / "practice.json")["notebook_sha256"] == prev_build["notebook"]
        )
        assert read(new / "practice.json")["notebook_sha256"] == new_build["notebook"]
        course = steering(earlier, new)
        frame = course["first_different_request"]
        first = None
        if frame is not None:
            veto = next(
                (
                    row
                    for row in decisions[road]["comparisons"]
                    if row["frame"] == frame and not row["used_wider"]
                ),
                None,
            )
            old = next(
                (row for row in old_choices[road]["accepted"] if row["frame"] == frame),
                None,
            )
            if (
                veto
                and old
                and course["picture_at_request"] == [old["picture"], veto["picture"]]
                and old["picture"] == veto["picture"]
            ):
                assert (
                    old["original"] == veto["ordinary"]["plan"]
                    and old["wider"] == veto["wider"]["plan"]
                )
                first = dict(
                    frame=frame,
                    picture=old["picture"],
                    old_clear=old["original_clear"],
                    wider_clear=old["wider_clear"],
                    ordinary_scored=veto["ordinary"]["scored"],
                    wider_scored=veto["wider"]["scored"],
                    ordinary=old["original"],
                    wider=old["wider"],
                )
        crash_frames = new_results["roads"][road]["trial"]["crash_frames"]
        vetoes = []
        for choice in decisions[road]["comparisons"]:
            if choice["used_wider"]:
                continue
            frame = choice["frame"]
            life = bisect_right(crash_frames, frame)
            vetoes.append(
                dict(
                    frame=frame,
                    picture=choice["picture"],
                    life=life + 1,
                    ticks_to_next_crash=crash_frames[life] - frame
                    if life < len(crash_frames)
                    else None,
                )
            )
        data[road] = dict(
            vs_earlier=course,
            vs_release=new_results["comparisons"][road],
            first_stripe_veto=first,
            vetoes=vetoes,
        )
    return data


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("current", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    found = compare(args.originals.resolve(), args.current.resolve())
    if args.check:
        assert found == read(HERE / "same-road.json")
    else:
        save(HERE / "same-road.json", found)
    print({r: row["first_stripe_veto"] for r, row in found.items()})
