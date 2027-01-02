"""Bind readable HUD counters to the original release-gesture trial cameras."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import ceil
from pathlib import Path

from PIL import Image, ImageDraw


SCORE_BOXES = {"pulse": (728, 116, 872, 181), "junojs": (720, 43, 880, 108)}
VIEWPORT_SIZE = (1600, 1000)
FRAMES_PER_SECOND = 20
FRAMES_PER_DECISION = 4


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, document):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def checked_capture(root, stage_id, registration, game, arm):
    lane = root / "capture" / game / arm
    episode = lane / "episodes" / game
    receipt_path = lane / "receipt.json"
    receipt = read(receipt_path)
    expected_player = registration["players"][arm]["sha256"]
    if (receipt["registration"], receipt["game"], receipt["arm"], receipt["notebook"]) != (
        stage_id, game, arm, expected_player
    ):
        raise ValueError(f"{game}/{arm}: capture differs from the registered identity")
    for name, expected in receipt["files"].items():
        file = (lane / name).resolve()
        if not file.is_relative_to(lane) or fingerprint(file) != expected:
            raise ValueError(f"{game}/{arm}: captured file differs at {name}")
    for name in ("gateway.json", "turns.jsonl"):
        if (episode / name).relative_to(lane).as_posix() not in receipt["files"]:
            raise ValueError(f"{game}/{arm}: missing pinned {name}")

    gateway = read(episode / "gateway.json")
    turns = [json.loads(line) for line in (episode / "turns.jsonl").read_bytes().splitlines()]
    seconds = gateway["render_stats"]["game_s"]
    if (gateway["game_id"], gateway["seed"], gateway["status"], seconds, gateway["steps"]) != (
        game, registration["seeds"][game], "ok", registration["seconds"], len(turns)
    ):
        raise ValueError(f"{game}/{arm}: organizer receipt has the wrong seed, clock, or callback count")
    by_frame = {turn["frame"]: turn["jpeg"] for turn in turns}
    if (not by_frame or list(by_frame) != sorted(by_frame) or len(by_frame) != len(turns)
        or any(turn["frame"] % FRAMES_PER_DECISION or not 0 < turn["frame"] < seconds * FRAMES_PER_SECOND
               or turn["elapsed"] != turn["frame"] / FRAMES_PER_SECOND for turn in turns)):
        raise ValueError(f"{game}/{arm}: callback frames differ from the registered game clock")

    shutters = []
    for photo in sorted(episode.glob("frame-*.jpg")):
        frame = int(photo.stem.removeprefix("frame-"))
        pinned = receipt["files"].get(photo.relative_to(lane).as_posix())
        if pinned is None or by_frame.get(frame) != pinned:
            raise ValueError(f"{game}/{arm}: {photo.name} differs from the acknowledged camera")
        shutters.append({"frame": frame, "file": photo.relative_to(root).as_posix(), "jpeg_sha256": pinned})
    if not shutters or (shutters[0]["frame"], shutters[-1]["frame"]) != (turns[0]["frame"], turns[-1]["frame"]):
        raise ValueError(f"{game}/{arm}: the retained cameras omit the first or last callback")

    confirmed = 0
    gestures = []
    for turn, following in zip(turns, turns[1:]):
        reply = turn["reply"]
        ack = following["previous"]
        if (ack.get("tool") == reply["tool"] and ack.get("frame") == following["frame"]
            and ack.get("ok") is True and not any(ack.get(field) for field in ("notice", "error", "dropped"))):
            confirmed += 1
            if proof := reply.get("meta", {}).get("release_gesture"):
                gestures.append({"issued_frame": turn["frame"], "confirmed_frame": following["frame"],
                                 "tool": reply["tool"], "target": proof["target"], "color": proof["color"]})
    expected_turns = ceil(seconds * FRAMES_PER_SECOND / FRAMES_PER_DECISION) - 1
    peak = gateway["referee_best"]
    if peak is not None and (type(peak) is not int or peak < 0):
        raise ValueError(f"{game}/{arm}: organizer peak is invalid")
    return {
        "game": game,
        "arm": arm,
        "seed": gateway["seed"],
        "notebook_sha256": expected_player,
        "capture_receipt_sha256": fingerprint(receipt_path),
        "seconds": seconds,
        "organizer_peak": peak,
        "organizer_normalized": gateway["score"],
        "decisions": len(turns),
        "confirmed_followups": confirmed,
        "missed_slots": expected_turns - len(turns),
        "confirmed_release_gestures": gestures,
        "crop_box": list(SCORE_BOXES[game]),
        "samples": shutters,
    }


def retained_samples(study, profile):
    study = study.resolve()
    registration_path = study / "registration.json"
    registration = read(registration_path)
    stage_id = fingerprint(registration_path)
    root = study / "mac" if profile == "mac" else study
    if profile == "mac":
        runtime_files = (root / "runtime.json",)
    else:
        if (root / "game-exit").read_text().strip() != "0":
            raise ValueError("Ubuntu has no successful game-exit receipt")
        runtime_files = (root / "runtime-0.json", root / "runtime-1.json")
    runtime = [read(path) for path in runtime_files]
    if any(receipt["registration"] != stage_id for receipt in runtime):
        raise ValueError("Runtime evidence belongs to a different registration")

    lanes = [checked_capture(root, stage_id, registration, game, arm) for game, arm in registration["order"]]
    for game in registration["games"]:
        arms = [lane for lane in lanes if lane["game"] == game]
        if len(arms) != 2 or len({lane["samples"][0]["jpeg_sha256"] for lane in arms}) != 1:
            raise ValueError(f"{game}: the two registered arms lack a shared opening camera")
    sample_digest = sha256(json.dumps([(lane["game"], lane["arm"], lane["samples"]) for lane in lanes],
                                      sort_keys=True).encode()).hexdigest()
    return root, {"registration": stage_id, "profile": profile, "runtime": runtime,
                  "sample_set_sha256": sample_digest, "lanes": lanes}


def make_crops(root, evidence, output):
    lanes = evidence["lanes"]
    header_width, column_width, row_height = 112, 162, 84
    columns = max(len(lane["samples"]) for lane in lanes)
    picture = Image.new("RGB", (header_width + columns * column_width, len(lanes) * row_height), "white")
    labels = ImageDraw.Draw(picture)
    for row, lane in enumerate(lanes):
        y = row * row_height
        labels.text((2, y + 4), f"{lane['game']} {lane['arm']}", fill="black")
        for column, sample in enumerate(lane["samples"]):
            x = header_width + column * column_width
            labels.text((x, y + 4), f"Frame {sample['frame']}", fill="black")
            with Image.open(root / sample["file"]) as image:
                if image.size != VIEWPORT_SIZE:
                    raise ValueError(f"Unexpected score viewport in {sample['file']}")
                picture.paste(image.crop(lane["crop_box"]), (x, y + 16))
    picture.save(output)


def compare_transcript(evidence, transcript):
    if transcript["sample_set_sha256"] != evidence["sample_set_sha256"]:
        raise ValueError("The visual transcript belongs to a different set of cameras")
    for lane in evidence["lanes"]:
        labeled = transcript["readings"][lane["game"]][lane["arm"]]
        if set(labeled) != {str(sample["frame"]) for sample in lane["samples"]}:
            raise ValueError("The visual transcript must account for every retained sample")
        scores = []
        for sample in lane["samples"]:
            score = labeled[str(sample["frame"])]
            if score is not None:
                if type(score) is not int or score < 0:
                    raise ValueError("A pictured score must be a nonnegative integer or unreadable")
                scores.append(score)
            sample["visible_score"] = score
        pictured = max(scores, default=None)
        peak = lane["organizer_peak"]
        if pictured is None:
            relation = "unreadable"
        elif peak is None:
            relation = "organizer_unavailable"
        elif pictured == peak:
            relation = "matches"
        elif pictured < peak:
            relation = "lower_bound"
        else:
            relation = "above_organizer_peak"
        lane.update(visible_peak=pictured, peak_agreement=relation, readable_samples=len(scores),
                    max_unsampled_gap_frames=max((later["frame"] - earlier["frame"]
                                                 for earlier, later in zip(lane["samples"], lane["samples"][1:])), default=0))
    evidence["reading_method"] = "Manual transcription from the retained score crops. Null means no readable counter."
    return evidence


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--profile", required=True, choices=("mac", "ubuntu"))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--transcript", type=Path)
    args = parser.parse_args()
    root, evidence = retained_samples(args.study, args.profile)
    args.output.mkdir(parents=True, exist_ok=True)
    make_crops(root, evidence, args.output / "score-crops.png")
    if args.transcript:
        evidence = compare_transcript(evidence, read(args.transcript))
        write(args.output / "camera-evidence.json", evidence)
    else:
        write(args.output / "sample-manifest.json", evidence)
    print(evidence["sample_set_sha256"], args.output)


if __name__ == "__main__":
    main()
