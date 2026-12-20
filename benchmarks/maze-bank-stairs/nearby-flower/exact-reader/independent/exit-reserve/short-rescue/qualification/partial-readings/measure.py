"""Join the two April games and verify each new optical record and replay receipt."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
QUAL = run_path(str(HERE.parent / "check.py"))
SLOTS = ("april-regression-candidate", "april-reading-diagnostic")


def compact(value):
    return json.dumps(value, separators=(",", ":")).encode()


def transcript(rows, count):
    digest = sha256()
    for row in list(rows.values())[:count]:
        packet = [row["frame"], row["image_sha256"], row["tool"], row["params"]]
        digest.update(json.dumps(packet, sort_keys=True, separators=(",", ":")).encode() + b"\n")
    return digest.hexdigest()


def openings(rows):
    return {r["frame"]: r["image_sha256"] for r in rows.values() if r["seconds"] <= 12}


def verify_opening_images(path, wanted):
    with tarfile.open(path, "r|xz") as archive:
        seen = set()
        for item in archive:
            data = archive.extractfile(item).read()
            digest = sha256(data).hexdigest()
            assert item.isfile() and item.name == digest + ".jpg" and digest not in seen
            seen.add(digest)
    assert seen == wanted


def read_game(slot, folder, day="2026-04-24"):
    ids = QUAL["SCHEDULE"]["identities"]()
    game = QUAL["PAIR"]["maze_run"](slot, "candidate", day, folder=folder,
                                     identities=ids, allow_first_floor_pair=True)
    QUAL["audit_game"](game)
    return game


def compare():
    old, left, old_files, first = read_game(SLOTS[0], HERE.parent)
    new, right, new_files, later = read_game(SLOTS[1], HERE)
    assert first["end_ns"] < later["start_ns"]
    assert old["seed"] == new["seed"] and old["opening_walls_sha256"] == new["opening_walls_sha256"]
    receipts = [json.loads((HERE / name).read_bytes()) for name in ("old-prefix.json", "diagnostic-replay.json")]
    for rows, proof in zip((left, right), receipts, strict=True):
        assert proof["notebook"] == later["notebook"]
        assert transcript(rows, proof["matching_turns"]) == proof["controls_sha256"]
    old_replay, repaired = receipts
    cut = old_replay["frame"]
    assert old_replay["status"] == "unavailable_scene" and old_replay["matching_turns"] == cut // 4 - 1
    assert left[cut]["image_sha256"] == old_replay["image"] and left[cut]["maze_tiles"] is None
    assert all("maze_scene" not in r for r in left.values())
    control = json.loads((HERE / "negative-control.json").read_bytes())
    assert control["notebook"] == later["notebook"] and control["status"] == "different_action"
    assert control["controls_sha256"] == transcript(right, control["matching_turns"])
    assert control["frame"] == cut and control["matching_turns"] == cut // 4 - 1
    assert control["recorded"] != control["replayed"] == [right[cut]["tool"], right[cut]["params"]]

    inventory = json.loads((HERE / "jpeg-inventory.json").read_bytes())
    for slot, rows, files in zip(SLOTS, (left, right), (old_files, new_files), strict=True):
        images = inventory[slot]
        assert all(images[f"opening/{f:05}.jpg"]["sha256"] == h for f, h in openings(rows).items())
        for name, jpeg in files.items():
            if name.endswith(".jpg"):
                assert images[name] == {"sha256": sha256(jpeg).hexdigest(), "bytes": len(jpeg)}
    wanted = set(openings(left).values()) | set(openings(right).values())
    verify_opening_images(HERE / "opening-images.tar.xz", wanted)

    fields = {"pictures": ["image_sha256", "image_bytes"], "controls": ["tool", "params"],
              "motion_boards": ["maze_tiles"], "score_panels": ["hud"]}
    differences = {label: [f for f in sorted(left.keys() & right.keys())
                            if any(left[f].get(k) != right[f].get(k) for k in keys)]
                   for label, keys in fields.items()}
    partials = []
    for frame, row in right.items():
        expected = row["seconds"] > 12 and row["maze_tiles"] is None
        assert ("maze_scene" in row) == expected
        if not expected:
            continue
        scene = row["maze_scene"]
        assert set(scene) == {"cells", "hud"} and isinstance(scene["cells"], str)
        assert len(scene["cells"]) == 600 and isinstance(scene["hud"], dict)
        extra = len(compact(row)) - len(compact({k: v for k, v in row.items() if k != "maze_scene"}))
        partials.append(dict(frame=frame, image=row["image_sha256"], scene_hud=scene["hud"],
                             score_panel=row.get("hud"), player_tiles=scene["cells"].count("@"),
                             stair_tiles=scene["cells"].count(">"), json_bytes=extra))

    before, after = [inventory[s] for s in SLOTS]
    photo_changes = [name for name in sorted(before.keys() | after.keys()) if before.get(name) != after.get(name)]
    missing = {"first_only": sorted(left.keys() - right.keys()), "diagnostic_only": sorted(right.keys() - left.keys())}
    sizes = [p["json_bytes"] for p in partials]
    repaired_here = any(p["frame"] == cut and p["image"] == old_replay["image"] for p in partials)
    matched_frames = list(right.values())[:repaired["matching_turns"]]
    opening_turns = [r for r in matched_frames if r["seconds"] <= 12]
    recorded_inputs = {
        "jpeg_turns_in_opening": len(opening_turns),
        "jpeg_bytes_in_opening_with_repeats": sum(r["image_bytes"] for r in opening_turns),
        "jpeg_bytes_received_by_live_player": sum(r["image_bytes"] for r in right.values()),
        "eligible_board_turns_after_opening": sum(r["maze_tiles"] is not None for r in matched_frames if r["seconds"] > 12),
        "partial_board_turns_after_opening": repaired["partial_readings_used"],
    }
    return dict(day="2026-04-24", candidate=later["notebook"], first_peak=old["peak"], diagnostic_peak=new["peak"],
                first_turns=len(left), diagnostic_turns=len(right), missing=missing, differences=differences,
                first_controls=old["controls"], diagnostic_controls=new["controls"],
                partial_readings=partials, total_added_json_bytes=sum(sizes), maximum_added_json_bytes=max(sizes, default=0),
                first_jpegs=len(before), diagnostic_jpegs=len(after), jpeg_file_differences=photo_changes,
                opening_frames_per_game=[len(openings(left)), len(openings(right))], unique_opening_jpegs=len(wanted),
                before_replay=old_replay, after_replay=repaired, replay_input=recorded_inputs,
                altered_answer_detected_at=control["frame"],
                passed=old["full_and_clean"] and new["full_and_clean"] and repaired_here
                and all(not value for value in (*missing.values(), *differences.values()))
                and not photo_changes and max(sizes, default=0) < 1024
                and repaired["status"] == "matched" and repaired["matching_turns"] == len(left) == len(right) == 2999
                and repaired["partial_readings_used"] == len(partials))


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
