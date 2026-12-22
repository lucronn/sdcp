"""Read the public Cavebots games, compare their starting maps and score both drivers."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "pictured-mining"), str(HERE.parent / "neighboring-rocks"),
                str(HERE.parents[1] / "mining-endurance")]
from audit import assess_recording, read
from survival import BattleHistory
from survey import CENTERS, grid_kind

PINS = read(HERE / "identity.json")
CASES = {"aug": ("2026-08-16", "mine-full-shift-aug16"), "nov": ("2026-11-03", "first-known-mine-nov03")}


def stock_brief(info):
    assert all(sha256(info[key].encode()).hexdigest() == digest for key, digest in PINS["brief_sha256"].items())


def opening_tiles(folder, turns):
    frames = []
    by_frame = {row["frame"]: row for row in turns}
    for tick in (16, 20):
        row = by_frame[tick]
        assert row["frame"] == tick and row["cave_scene"] == "battle"
        assert not any(t.get("dig_click") for t in turns if t["frame"] <= tick)
        with Image.open(folder / "pictures" / (row["image_sha256"] + ".jpg")) as image:
            image.draft("RGB", (480, 270))
            board = image.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)
        frames.append({pt: grid_kind(board, pt)[0] for pt in CENTERS})
    first, second = frames
    return {pt: tile for pt, tile in first.items() if tile and tile == second[pt]}


def first_different(turns, packets):
    shared = True
    previous = 0
    for tick in sorted(turns[0].keys() | turns[1].keys()):
        shared = shared and tick == previous + 4
        previous = tick
        if tick not in turns[0] or tick not in turns[1]:
            shared = False
            continue
        a, b = (arm[tick] for arm in turns)
        pa, pb = (arm[tick] for arm in packets)
        same_packet = pa["recent"] == pb["recent"] and pa["held"] == pb["held"]
        shared = shared and same_packet
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            return dict(frame=a["frame"], seconds=a["seconds"], same_input=same_packet, same_history=shared,
                        released=dict(tool=a["tool"], params=a["params"], picture=pa["image"]),
                        trial=dict(tool=b["tool"], params=b["params"], picture=pb["image"]))
    return None


def first_purchase(result):
    return result["purchases"][0]["observed_frame"] / 20 if result["purchases"] else None


def previous_generator_label(folder, packets, change):
    from agent import cave_image, cave_role

    if not change or not change["same_history"] or change["trial"]["tool"] != "click":
        return None
    params = change["trial"]["params"]
    target = [params["x"], params["y"]]
    width, height = (packets[min(packets)]["info"][key] for key in ("width", "height"))
    point = (round(target[0] * 960 / width), round(target[1] * 540 / height))
    for tick in sorted((t for t in packets if t < change["frame"]), reverse=True):
        packet = packets[tick]
        if packet["held"].get("pointer") != target:
            continue
        picture = (folder / "pictures" / (packet["image"] + ".jpg")).read_bytes()
        if cave_role(cave_image(picture), point) == "generator":
            return dict(frame=packet["frame"], seconds=packet["seconds"], picture=packet["image"], pointer=target)
    return None


def gain(released, trial):
    return round(released - trial, 2) if released is not None and trial is not None else None


def measure(root, full):
    boards, pairs = {}, {}
    duration = 600 if full else 90
    for name, (day, salt) in CASES.items():
        arms, turns, packets, tiles = {}, [], [], []
        prefix = ("full-" if full else "") + name + "-"
        for role in ("released", "trial"):
            folder = root / (prefix + role)
            history = BattleHistory()
            score = assess_recording(folder, folder / "pictures", PINS[role], duration, day, salt,
                                     stock_brief, history.observe)
            episode = read(folder / "practice.json")
            game, = read(folder / "gga_run_details.json")["per_game_results"]
            assert game["steps"] == score["turns"] == game["cadence_stats"]["replies"]
            if not full:
                assert score["clean"] and score["turns"] == duration * 5 - 1
            full_delivery = (game["render_stats"]["input_timeouts"] == 0 and game["elapsed_s"] == duration
                             and game["picture_stats"]["drawn"] == duration * 20)
            if full:
                score["clean"] = score["clean"] and full_delivery
            else:
                assert full_delivery
            assert episode["raw_score"] == score["raw_score"]
            rows = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
            by_frame = {row["frame"]: row for row in rows}
            observed = {p["frame"]: p for p in read(folder / "pictures.json")}
            expected = set(range(4, duration * 20, 4))
            assert by_frame.keys() == observed.keys() and by_frame.keys() <= expected
            assert len(by_frame) == len(rows)
            turns.append(by_frame)
            packets.append(observed)
            if full:
                missing = sorted(expected - by_frame.keys())
                score["delivery"] = dict(scheduled_turns=len(expected), missing_turn_frames=missing,
                                         unavailable_camera_frames=[t for f in missing for t in range(f - 3, f + 1)],
                                         drawn_frames=game["picture_stats"]["drawn"], late_replies=game["cadence_stats"]["behind"],
                                         input_timeouts=game["render_stats"]["input_timeouts"])
                if missing:
                    assert not score["clean"]
            tiles.append(opening_tiles(folder, rows))
            score["first_dig_s"] = score["dig_frames"][0] / 20 if score["dig_frames"] else None
            score["first_purchase_s"] = first_purchase(score)
            score["printed_defeat_s"] = max((item["card"]["duration_s"] for item in history.dialogs), default=None)
            assert score["printed_defeat_s"] == episode["cave_survival"]["best_displayed_defeat_duration_s"]
            score["last_scene"] = history.segments[-1]["scene"]
            score["opening_battle"] = by_frame[16]["image_sha256"]
            arms[role] = score
        old, new = arms["released"], arms["trial"]
        assert old["seed"] == new["seed"] and old["opening_battle"] == new["opening_battle"]
        assert tiles[0] == tiles[1] and tiles[0]
        boards[name] = tiles[0]
        change = first_different(turns, packets)
        label = previous_generator_label(root / (prefix + "trial"), packets[1], change)
        shared_ticks = sorted(turns[0].keys() & turns[1].keys())
        common_controls = ((turns[0][t], turns[1][t]) for t in shared_ticks)
        matching_controls = sum((a["tool"], a["params"]) == (b["tool"], b["params"]) for a, b in common_controls)
        matching_pictures = sum(
            a == b for t in shared_ticks for a, b in zip(packets[0][t]["recent"], packets[1][t]["recent"], strict=True)
        )
        pairs[name] = dict(**arms, first_different=change, previous_label=label,
                           matching_controls=matching_controls, matching_camera_frames=matching_pictures,
                           dig_gain_s=gain(old["first_dig_s"], new["first_dig_s"]),
                           purchase_gain_s=gain(old["first_purchase_s"], new["first_purchase_s"]))
    a, b = boards.values()
    differences = [dict(point=list(pt), aug=a[pt], nov=b[pt]) for pt in sorted(a.keys() & b.keys()) if a[pt] != b[pt]]
    assert differences, "The two games need different pictured layouts"
    kept_outcomes = all(pair["trial"]["excavations"] >= pair["released"]["excavations"]
                        and len(pair["trial"]["purchases"]) >= len(pair["released"]["purchases"])
                        and pair["trial"]["survival_s"] >= pair["released"]["survival_s"] - (0 if full else .2)
                        for pair in pairs.values())
    if full:
        benefit = any(pair["trial"]["excavations"] > pair["released"]["excavations"] or
                      len(pair["trial"]["purchases"]) > len(pair["released"]["purchases"]) for pair in pairs.values())
    else:
        benefit = any(value is not None and value >= 1 for pair in pairs.values()
                      for value in (pair["dig_gain_s"], pair["purchase_gain_s"]))
    clean = all(pair[role]["clean"] for pair in pairs.values() for role in ("released", "trial"))
    return dict(game_seconds=duration, pairs=pairs, different_stable_tiles=differences, advance=clean and kept_outcomes and benefit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument("source", type=Path, help="Unpacked published practice source")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    result = measure(args.games, args.full)
    output = HERE / ("full-results.json" if args.full else "results.json")
    if args.write:
        output.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(output)
    for name, pair in result["pairs"].items():
        print(name, [(role, pair[role]["first_dig_s"], pair[role]["first_purchase_s"], pair[role]["excavations"],
                      len(pair[role]["purchases"]), pair[role]["survival_s"]) for role in ("released", "trial")])
    print("Different stable tile types:", len(result["different_stable_tiles"]), "Advance:", result["advance"])
