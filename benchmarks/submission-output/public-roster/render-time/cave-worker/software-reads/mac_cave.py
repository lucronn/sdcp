"""Read the ten-minute Mac callback clocks and check each pictured building payment."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import time

HERE = Path(__file__).resolve().parent
RENDER = HERE.parents[1]
ROSTER = RENDER.parent
BENCH = ROSTER.parents[1]
sys.path[:0] = [str(RENDER / "practice"), str(BENCH / "cave-three-nine")]
from check_cli import verify, lines, callback_time_in_frames
from optics import field_mask, read_number


def pictures(run, output):
    episode = json.loads((run / "practice.json").read_bytes())
    names = set()
    both = episode["cave_survival"]["best_battle_hud_interval"]
    if both:
        names.update(image["image"] for image in both["images"].values())
    for purchase in episode["cave_builds"]["verified"]:
        names.add(f"cave_build_offer-{purchase['frame']}.jpg")
        names.add(purchase["image"])
    with tarfile.open(output, "x:xz", preset=2) as archive:
        for name in sorted(names):
            archive.add(run / name, arcname=name)


def intervals(folder):
    import gzip

    with tarfile.open(folder / "mac-clocks.tar.xz") as tape:
        episode = json.load(tape.extractfile("practice.json"))
        frames = lines(
            gzip.decompress(tape.extractfile(episode["render_timing"]["file"]).read())
        )
        callbacks = [
            r["agent_clock"]
            for r in lines(tape.extractfile("decision-timings.jsonl").read())
        ]
    return frames, callbacks


def compare_readers(folder):
    frames, callbacks = intervals(folder)

    def pairwise():
        return sum(
            max(0, min(c["end_ns"], f["end_ns"]) - max(c["start_ns"], f["start_ns"]))
            for c in callbacks
            for f in frames
        )

    rows = []
    for name, fn in (
        ("pairwise", pairwise),
        ("indexed", lambda: callback_time_in_frames(callbacks, frames)),
        ("indexed", lambda: callback_time_in_frames(callbacks, frames)),
        ("pairwise", pairwise),
    ):
        start = time.perf_counter_ns()
        ns = fn()
        rows.append(
            dict(method=name, elapsed_ns=time.perf_counter_ns() - start, overlap_ns=ns)
        )
    assert len({r["overlap_ns"] for r in rows}) == 1
    return dict(frames=len(frames), callbacks=len(callbacks), runs=rows)


def measure(folder):
    clocks = verify(folder / "mac-clocks.tar.xz", "mapped", seconds=600)
    with tarfile.open(folder / "mac-clocks.tar.xz") as archive:
        episode = json.load(archive.extractfile("practice.json"))
        (raw,) = json.load(archive.extractfile("gga_run_details.json"))[
            "per_game_results"
        ]
        turns = {
            r["frame"]: r for r in lines(archive.extractfile("turns.jsonl").read())
        }
    assert episode["game"] == raw["game_id"] == "cavebots"
    old = json.loads((ROSTER / "mac.json").read_bytes())["games"]["cavebots"]
    assert episode["seed"] == raw["seed"] == old["seed"]
    with tarfile.open(ROSTER / "mac-public.tar.xz") as reference:
        earlier = {
            r["frame"]: r
            for r in lines(reference.extractfile("games/cavebots/turns.jsonl").read())
        }
    assert set(earlier) == set(turns)
    same_actions = sum(
        (r["tool"], r["params"]) == (earlier[i]["tool"], earlier[i]["params"])
        for i, r in turns.items()
    )
    costs = []
    compared_pictures = set()
    with tarfile.open(folder / "mac-builds.tar.xz") as archive:

        def photo(note, frame):
            data = archive.extractfile(note["image"]).read()
            digest = sha256(data).hexdigest()
            if "image_sha256" in turns[frame]:
                assert digest == turns[frame]["image_sha256"]
            assert digest == earlier[frame]["image_sha256"]
            compared_pictures.add(frame)
            return data

        interval = episode["cave_survival"]["best_battle_hud_interval"]
        for side, note in interval["images"].items():
            assert (
                sha256(photo(note, interval[side + "_frame"])).hexdigest()
                == note["sha256"]
            )
        assert (
            round(interval["end_s"] - interval["start_s"], 1) == interval["duration_s"]
        )
        for purchase in episode["cave_builds"]["verified"]:
            frame, accepted, observed = [
                purchase[k] for k in ("frame", "applied_frame", "observed_frame")
            ]
            offer = turns[frame]["cave_build_offer"]
            assert turns[observed]["cave_build_spend"] == purchase
            receipt = turns[accepted]["previous"]
            assert (
                frame < accepted < observed
                and receipt["ok"]
                and receipt["error"] is None
            )
            assert receipt["tool"] == turns[frame]["tool"]
            assert frame < receipt["run_frame"] <= receipt["received_frame"] <= accepted
            assert (
                offer["recipe"] == purchase["recipe"]
                and offer["cost"] == purchase["cost"]
            )
            price = []
            for note, at in ((offer, frame), (purchase, observed)):
                mask = field_mask(BytesIO(photo(note, at)), 749)
                price.append(read_number(mask, 0, practice=True))
            recorded = [purchase["stone"], purchase["stone_after"]]
            assert recorded[0] - recorded[1] == purchase["cost"]
            costs.append(
                dict(
                    frame=frame,
                    recipe=purchase["recipe"],
                    cost=purchase["cost"],
                    recorded_stone=recorded,
                    reread_stone=price,
                    pixels_agree=price == recorded,
                )
            )
    game = clocks["games"]["cavebots"]
    assert (
        game["replies"] == 2999 and game["frames"] == 12000 and game["seconds"] == 600
    )
    comparison = json.loads((folder / "reader-times.json").read_text())
    assert (comparison["frames"], comparison["callbacks"]) == (
        game["frames"],
        game["replies"],
    )
    ordered = comparison["runs"]
    assert [r["method"] for r in ordered] == [
        "pairwise",
        "indexed",
        "indexed",
        "pairwise",
    ]
    assert all(
        r["elapsed_ns"] > 0 and r["overlap_ns"] == game["callback_during_frames_ns"]
        for r in ordered
    )
    return dict(
        notebook=clocks["notebook"],
        seed=raw["seed"],
        seconds=game["seconds"],
        replies=game["replies"],
        frames=game["frames"],
        episode_wall_s=raw["render_stats"]["episode_wall_s"],
        advancing_frames_s=round(game["frame_ns"] / 1e9, 3),
        tick_s=round(episode["render_timing"]["tick_ns"] / 1e9, 3),
        picture_wait_s=round(game["picture_wait_ns"] / 1e9, 3),
        callback_s=round(game["callback_ns"] / 1e9, 3),
        callback_during_frames_s=round(game["callback_during_frames_ns"] / 1e9, 3),
        callback_outside_frame_ns=game["callback_ns"]
        - game["callback_during_frames_ns"],
        paid_buildings=len(costs),
        payments=costs,
        original_mac_buildings=old["pictured"]["paid_buildings"],
        matching_controls_vs_prior_mac=same_actions,
        matched_pictures_vs_prior_mac=len(compared_pictures),
        pictured_battle_s=interval["duration_s"],
        organizer_reading=raw.get("score"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pack-pictures", nargs=2, type=Path, metavar=("RUN", "ARCHIVE")
    )
    parser.add_argument("--compare-readers", action="store_true")
    parser.add_argument("folder", nargs="?", type=Path, default=HERE)
    args = parser.parse_args()
    if args.pack_pictures:
        pictures(*args.pack_pictures)
    else:
        print(
            json.dumps(
                (compare_readers if args.compare_readers else measure)(args.folder),
                indent=2,
            )
        )
