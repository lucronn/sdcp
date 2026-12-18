"""Exercise the ordinary receipt and image readers against the original three-frame purchase.

Optionally pass the contest practice checkout with the organizer SDK on PYTHONPATH.
"""
import argparse
import gzip
from hashlib import sha256
from inspect import getsource
import json
from pathlib import Path
import sys
import tarfile
from zipfile import ZipFile

from PIL import Image


def exercise(contest):
    if contest:
        sys.path.insert(0, str(contest))
    from archive import PRIOR, STUDY, PracticeRegions, cave_ink, read_gzip
    import public_observer
    if contest:
        import cave_excavation
        import cave_practice
        import cave_practice_digits
        assert Path(cave_practice_digits.__file__).resolve().parent == contest
        assert cave_practice.cave_number is cave_excavation.cave_number is cave_practice_digits.cave_number
        assert (contest / "cave_practice_digits.py").read_bytes() == Path(__file__).with_name(
            "cave_practice_digits.py").read_bytes()
        assert getsource(public_observer.BuildReadback.observe) == getsource(cave_practice.BuildReadback.observe)
        assert getsource(public_observer.applied) == getsource(cave_excavation.applied)
        BuildReadback, read_scene = cave_practice.BuildReadback, cave_practice.read_scene
    else:
        BuildReadback, read_scene = public_observer.BuildReadback, public_observer.read_scene
    source = read_gzip(PRIOR / "ten-minutes/trial/run.json.gz")["episodes"][0]["turns"]
    rows = {r["frame"]: r for r in source}
    with tarfile.open(PRIOR / "ten-minutes/event-pictures.tar.xz") as archive:
        before = archive.extractfile(rows[3952]["image_sha256"]).read()
    after = (STUDY / "split/cave_build_spend-3960.jpg").read_bytes()
    assert all(sha256(data).hexdigest() == rows[frame]["image_sha256"]
               for frame, data in ((3952, before), (3960, after)))
    with gzip.open(STUDY / "split/observations.jsonl.gz", "rt") as stream:
        observed = {r["frame"]: r for r in map(json.loads, stream) if r["frame"] in (3952, 3956)}
    assert all(r["hash"] == rows[frame]["image_sha256"] for frame, r in observed.items())
    with ZipFile(STUDY / "split/regions.zip") as bank:
        regions = PracticeRegions(bank)
        start_mask = cave_ink(regions.image(observed[3952]["offer_pixels"]["stone"], (80, 28)))
        with Image.open(Path(__file__).with_name("cave-practice-stone-18.png")) as fixture:
            assert fixture.size == start_mask.size and fixture.tobytes() == start_mask.tobytes()
        patch = regions.image(observed[3956]["build_stone"], (80, 28))
    middle_hud = Image.new("L", (960, 28))
    middle_hud.paste(cave_ink(patch), (749, 0))
    last_pointer = next(r["params"] for r in reversed(source)
                        if r["frame"] <= 3952 and "x" in r["params"] and "y" in r["params"])
    pointer = [last_pointer["x"], last_pointer["y"]]
    def packet(frame, image):
        row = rows[frame]
        return dict(frame=frame, elapsed_s=row["seconds"], last_action=dict(row["previous"]),
                    grid_frames=row["grid_frames"], image=image, held={"pointer": pointer})
    def reply(frame):
        return {key: rows[frame][key] for key in ("tool", "params")}
    outcomes = {}
    for case in ("original", "refused", "dropped", "wrong_skip", "missing_grid",
                 "out_of_order_delivery", "unchanged_balance", "obscured_balance"):
        observer = BuildReadback()
        scene, offer = observer.read_picture(packet(3952, before), reply(3952))
        assert scene == "battle" and offer["cave_build_offer"]["stone"] == 18
        interim = packet(3956, None)
        final = packet(3960, after)
        if case == "refused":
            interim["last_action"]["ok"] = False
        elif case == "dropped":
            final["last_action"]["dropped"] = True
        elif case == "wrong_skip":
            final["last_action"]["tool"] = "move"
        elif case == "missing_grid":
            del final["grid_frames"]
        elif case == "out_of_order_delivery":
            final["last_action"]["received_frame"] = final["frame"] + 1
        assert not observer.observe(interim, reply(3956), "battle", image=patch, hud=middle_hud)
        if case in ("unchanged_balance", "obscured_balance"):
            _, view, hud = read_scene(before)
            if case == "obscured_balance":
                hud.paste(0, (749, 0, 829, 28))
            result = observer.observe(final, reply(3960), "battle", image=view, hud=hud)
        else:
            _, result = observer.read_picture(final, reply(3960))
        spend = result.get("cave_build_spend")
        assert bool(spend) == (case == "original"), (case, spend)
        if spend:
            assert (spend["recipe"], spend["stone"], spend["stone_after"]) == ("smelter", 18, 13)
        outcomes[case] = bool(spend)
    return outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contest", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(exercise(args.contest.resolve() if args.contest else None), indent=2))
