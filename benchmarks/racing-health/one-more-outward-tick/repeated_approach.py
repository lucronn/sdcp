"""Align the native pictures, requests and accepted keys before every crash on road 523103."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from practice_pair import HERE, ROLES, read
from race_archives import unpack_archive

# Interior of the photographed road below the score and health display.
ROAD = (64, 128, 576, 576)


def recording(folder, role):
    audit = read(folder / (role + "-audit.json"))
    race = folder / ("corner2-" + role)
    with (race / "packets.jsonl").open() as src:
        packets = list(map(json.loads, src))
    with (race / "turns.jsonl").open() as src:
        turns = {r["frame"]: [r["tool"], r["params"]] for r in map(json.loads, src)}
    photos = {}
    accepted = {}
    for packet in packets:
        for seconds, key in packet["frames"]:
            assert photos.setdefault(round(seconds * 20), key) == key
        tick = packet["frame"]
        if (packet["last_action"] or {}).get("ok"):
            for when in range(tick, tick + 4):
                accepted[when] = next(
                    (step["keys"] for step in packet["program"]
                     if step["start_frame"] <= when < step["end_frame"]), []
                )
    crashes = audit["crash_frames"]
    assert len(crashes) >= 2 and audit["complete"] and audit["matched"] == len(turns) == 599
    assert len(photos) == 2396 and read(race / "practice.json")["practice_racing_layout"]["seed"] == 523103
    window = min(crashes[0] - min(photos), *(b-a for a, b in zip(crashes, crashes[1:])))

    @lru_cache(maxsize=None)
    def inspect_photo(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        with Image.open(BytesIO(raw)) as img:
            assert img.size == (640, 640)
            return sha256(img.convert("RGB").crop(ROAD).tobytes()).hexdigest()

    def suffix(observations, offset=1, step=1):
        matched = 0
        for distance in range(offset, window, step):
            values = [observations(t - distance) for t in crashes]
            if any(v is None or v != values[0] for v in values):
                break
            matched += 1
        return matched

    # Every centered packet includes its own digest, which must match the physical JPEG.
    for key in set(photos.values()):
        assert sha256((race / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
    last_offset = crashes[0] % 4 or 4
    assert all((t - last_offset) % 4 == 0 for t in crashes)
    start = crashes[0] - last_offset
    keys = [{"requested_at": t, "request": turns[t], "scheduled_from": t + 4,
             "accepted_keys": [accepted.get(s) for s in range(t + 4, t + 8)]}
            for t in range(start - 8, start + 1, 4)]
    return {"crash_frames": crashes, "life_score_peaks": audit["life_hud_peaks"],
            "spacing_frames": [b-a for a, b in zip(crashes, crashes[1:])],
            "max_search_frames": window - 1, "full_jpeg_suffix_frames": suffix(photos.get),
            "road_crop_suffix_frames": suffix(lambda t: inspect_photo(photos[t])),
            "request_suffix_decisions": suffix(turns.get, last_offset, 4),
            "accepted_keys_suffix_frames": suffix(accepted.get),
            "last_three_requests_first_life": keys, "last_visible_frames": [photos[t-1] for t in crashes]}


def measure(folder):
    readings = [recording(folder, r) for r in ROLES]
    assert readings[0] == readings[1]
    return {"seed": 523103, "fps": 20, "drivers": list(ROLES), "road_crop_xyxy": list(ROAD),
            "comparison": "Consecutive observations immediately before each of the five crashes. Requests use the last decision before each crash. The crash frames themselves are excluded.",
            **readings[0]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    entry = read(HERE / "archives.json")["first"]["corner2"]
    with TemporaryDirectory() as temp:
        folder = Path(temp) / "corner2"
        unpack_archive(entry, args.archives / entry["asset"], folder)
        result = measure(folder)
    output = HERE / "repeated-approach.json"
    if args.write:
        output.write_text(json.dumps(result, indent=2) + "\n")
    elif read(output) != result:
        raise ValueError("The repeated approach does not match the original cameras")
    print({k: v for k, v in result.items() if "suffix" in k})
