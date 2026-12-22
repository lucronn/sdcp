"""Score the frozen organizer records using the visible counter and four pad interiors."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image
import polars as pl
from stage import CONTROLS, PAD_CONTROLS

HERE = Path(__file__).resolve().parent
PADS = {"yellow": (247, 259), "blue": (470, 261), "red": (247, 471), "green": (469, 471)}
COUNTER = (332, 339, 388, 394)
RELEASE = "a0d888b85b35b6c7affa99dc4410873d8c973dd394a373078792a3044f57c4c2"


def read(path):
    return json.loads(path.read_bytes())


def inspect_image(path, labels):
    if sha256(path.read_bytes()).hexdigest() != path.stem:
        raise ValueError(f"Damaged picture: {path.name}")
    with Image.open(path) as jpeg:
        image = jpeg.convert("RGB")
        assert image.size == (720, 720)
        digit = sha256(image.crop(COUNTER).tobytes()).hexdigest()
        lit = [name for name, pos in PADS.items() if max(image.getpixel(pos)) > 180]
    return labels.get(digit, "unread"), "+".join(lit) or "none"


def assess(folder, labels):
    pictures = read(folder / "pictures.json")
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_text().splitlines()]
    practice = read(folder / "practice.json")
    official, = read(folder / "gga_run_details.json")["per_game_results"]
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [practice["gateway_row"]]
    assert official["score"] == practice["raw_score"]
    assert official["normalized_score"] == practice["gateway_row"]["score"]
    info = pictures[0]["info"]
    assert not {"title", "genre", "game_id"}.intersection(info)
    fps = info["fps"]
    cache = {path.stem: inspect_image(path, labels) for path in (folder / "pictures").glob("*.jpg")}
    frames = []
    clicks = []
    tools = Counter()
    for turn, packet in zip(turns, pictures, strict=True):
        assert turn["frame"] == packet["frame"] and turn["image_sha256"] == packet["image"]
        assert packet["recent"][-1] == [packet["seconds"], packet["image"]]
        tools[turn["tool"]] += 1
        if turn["tool"] == "click":
            clicks.append({"time": turn["seconds"], **turn["params"]})
        frames.extend(packet["recent"])
    assert len(turns) == official["steps"] == practice["steps"]
    assert all(round(t * fps) == i for i, (t, _) in enumerate(frames, start=1))
    assert set(cache) == {key for _, key in frames}
    counts = Counter(cache[key][0] for _, key in frames)
    transitions = []
    for seconds, key in frames:
        pads = cache[key][1]
        if not transitions or transitions[-1]["pads"] != pads:
            transitions.append(dict(time=seconds, pads=pads))
    click_receipts = [turn["previous"] for turn in turns
                      if turn["previous"].get("tool") == "click"]
    assert all(r["ok"] and r["run_frame"] is not None for r in click_receipts)
    first_seen = {}
    for i, (seconds, key) in enumerate(frames[1:], start=1):
        digit = cache[key][0]
        if digit == cache[frames[i - 1][1]][0]:
            first_seen.setdefault(digit, frames[i - 1][0])
    cadence = official["cadence_stats"]
    return dict(seed=official["seed"], seconds=official["elapsed_s"], notebook=practice["notebook_sha256"],
                controls=info["controls"],
                replies=cadence["replies"], scheduled=round(official["elapsed_s"] * fps / info["grid_frames"]) - 1,
                refused=cadence["refused"], dropped=cadence["dropped"], agent_errors=practice["agent_errors"],
                missed=practice["decision_grid"]["unobserved_points"], tools=dict(tools), clicks=clicks,
                applied_click_frames=[r["run_frame"] for r in click_receipts],
                drawn=official["picture_stats"]["drawn"], pictures=len(frames), distinct_jpegs=len(cache),
                pictures_per_counter=dict(counts), first_repeated_counter_s=first_seen,
                visible_pad_states=sorted({value[1] for value in cache.values()}),
                pad_changes=len(transitions) - 1, first_pad_states=transitions[:20],
                last_pad_change=transitions[-1],
                raw_score=official["score"], organizer_row=practice["gateway_row"]), frames


def collect(root):
    labels = read(HERE / "digits.json")
    results, frames = {}, {}
    for case in ("a", "b", "control", "pad", "revised-a", "revised-b",
                 "yellow-a", "yellow-b", "first-a", "first-b"):
        results[case], frames[case] = assess(root / case, labels)
        revised = case.startswith(("yellow-", "first-"))
        assert results[case]["controls"] == (PAD_CONTROLS if revised else CONTROLS)
        if case not in ("control", "pad", "first-a", "first-b"):
            assert results[case]["notebook"] == RELEASE
    assert results["control"]["notebook"] != RELEASE
    assert results["control"]["seed"] == results["a"]["seed"] != results["b"]["seed"]
    assert results["control"]["clicks"] == [{"time": 1.0, "x": 360, "y": 360}]
    assert results["pad"]["clicks"] == [{"time": 1.0, "x": 240, "y": 240}]
    for seed in ("a", "b"):
        assert all(results[prefix + seed]["seed"] == results[seed]["seed"]
                   for prefix in ("revised-", "yellow-", "first-"))
    assert results["first-a"]["notebook"] == results["first-b"]["notebook"] != RELEASE
    before = [(a, c) for a, c in zip(frames["a"], frames["control"]) if a[0] <= 1]
    after = [(a, c) for a, c in zip(frames["a"], frames["control"]) if a[0] > 1]
    different = [a[0] for a, c in after if a != c]
    pad_diff = [a[0] for a, p in zip(frames["a"], frames["pad"]) if a != p]
    return dict(games=results, unchanged_before_click=sum(a == c for a, c in before),
                pictures_before_click=len(before), first_changed_picture_s=min(different, default=None),
                first_pad_click_difference_s=min(pad_diff, default=None),
                repeated_original_pictures={k: sum(a == b for a, b in zip(frames[k], frames["revised-" + k], strict=True))
                                            for k in ("a", "b")},
                matched_pictures_across_release_games=sum(a == b for a, b in zip(frames["a"], frames["b"], strict=True)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    values = collect(args.records)
    if args.check and values != read(HERE / "results.json"):
        raise SystemExit("Archived result differs")
    print(json.dumps(values, indent=2))
