"""Identify exactly which original Linux scoreboard images a later recording can recover."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path


def recover(race, archived_circuit, labels):
    packets = json.loads((race / "pictures.json").read_bytes())
    manual = json.loads(labels.read_bytes())
    fresh = [json.loads(t) for t in (race / "turns.jsonl").read_bytes().splitlines()]
    with gzip.open(archived_circuit / "off_line/turns.jsonl.gz", "rt") as f:
        old = {r["frame"]: r for r in map(json.loads, f)}
    receipt = json.loads((archived_circuit / "practice.json").read_bytes())
    episode, = [e for e in receipt["episodes"] if e["game"] == "off_line"]
    assert manual["seed"] == episode["seed"] and len(packets) == len(manual["scores"])
    matched = []
    controls = 0
    for pkt, current, label in zip(packets, fresh, manual["scores"], strict=True):
        frame, key = pkt["frame"], pkt["image"]
        assert current["frame"] == frame and current["image_sha256"] == key
        assert sha256((race / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
        if frame not in old:
            continue
        original = old[frame]
        controls += (original["tool"], original["params"]) == (current["tool"], current["params"])
        if original["image_sha256"] == key:
            matched.append(dict(frame=frame, image_sha256=key, original_reading=original["race_score"],
                                transcribed=label))
    closing = next((m for m in matched if m["frame"] == max(old)), None)
    return dict(original_turns=len(old), matched_decision_pictures=len(matched), matched_controls=controls,
                last_original_confirmed=episode["racing"]["ongoing_through_frame"], closing_picture=closing)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("race", type=Path)
    cli.add_argument("archived_circuit", type=Path)
    cli.add_argument("labels", type=Path)
    args = cli.parse_args()
    print(json.dumps(recover(args.race, args.archived_circuit, args.labels), indent=2))
