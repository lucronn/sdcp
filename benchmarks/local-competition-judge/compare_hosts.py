"""Compare the same notebook making fresh decisions on two audited practice hosts."""

import argparse
import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops, ImageStat

from judge_schedule import digest, read, save


def load_panel(folder):
    report = read(folder / "judge.json")
    audit = read(folder / "audit.json")
    if (audit["report_sha256"] != digest(folder / "judge.json")
            or audit["notebook_sha256"] != report["notebook_sha256"] or audit["games"] != 16):
        raise ValueError("The panel differs from its audit")
    return report, audit


def traces(root, game):
    directory = root / "games" / game
    if (directory / "retry").is_dir():
        directory = directory / "retry"
    path = directory / "turns.jsonl"
    turns = [json.loads(row) for row in path.read_bytes().splitlines()] if path.is_file() else []
    inputs = {}
    for before, after in zip(turns, turns[1:]):
        receipt = after["previous"]
        if (receipt.get("ok") is True and not receipt.get("dropped") and not receipt.get("error")
                and receipt["tool"] == before["tool"] and receipt.get("frame") == after["frame"]):
            inputs[after["frame"]] = (before["tool"], before["params"])
    return directory, turns, inputs


def match_frames(first, second):
    common = sorted(first.keys() & second.keys())
    different = [f for f in common if first[f] != second[f]]
    return dict(shared=len(common), exact=len(common) - len(different), first_only=len(first) - len(common),
                second_only=len(second) - len(common), first_different_frame=next(iter(different), None))


def compare_photos(a, b):
    directory_a, turns_a, _ = a
    directory_b, turns_b, _ = b
    pa, pb = ({t["frame"]: t["image_sha256"] for t in rows if t["seconds"] <= 12} for rows in (turns_a, turns_b))
    agreement = match_frames(pa, pb)
    total = 0.0
    for frame in pa.keys() & pb.keys():
        if pa[frame] == pb[frame]:
            continue
        name = f"{frame:05d}.jpg"
        with Image.open(directory_a / "opening" / name) as left, Image.open(directory_b / "opening" / name) as right:
            if left.size != right.size:
                raise ValueError("The compared camera viewports differ")
            difference = ImageChops.difference(left.convert("RGB"), right.convert("RGB"))
            total += sum(ImageStat.Stat(difference).mean) / 3
    agreement["mean_rgb_mae_0_to_255"] = total / agreement["shared"] if agreement["shared"] else None
    return agreement


def host_reading(row, turns):
    return dict(status=row["status"], game_seconds=row["game_seconds"], missed_slots=row["missed_slots"],
                decisions=len(turns), accepted=row["confirmed_input_receipts"], refused=row["refused"],
                dropped=row["dropped"], wall_capped_s=row["render"].get("wall_capped_s"), readings=row["readings"],
                browser=row["render"].get("browser"), renderer=row["render"].get("gl_renderer"),
                median_reply_ms=median(t["relay_ms"] for t in turns) if turns else None)


def compare(first, second):
    left, left_audit = load_panel(first)
    right, right_audit = load_panel(second)
    fields = ("notebook_sha256", "registration_sha256", "practice_runner_sha256", "requested_game_seconds",
              "practice_date", "seed_salt", "organizer_commit")
    if (any(left[k] != right[k] for k in fields)
            or left_audit["camera_source_sha256"] != right_audit["camera_source_sha256"]):
        raise ValueError("The participant, referee or game conditions differ")
    games = []
    for lrow, rrow in zip(left["per_game"], right["per_game"], strict=True):
        name = lrow["game"]
        if name != rrow["game"] or lrow["seed"] != rrow["seed"]:
            raise ValueError("Game order or seeds differ")
        a, b = traces(first, name), traces(second, name)
        issued = [{t["frame"]: (t["tool"], t["params"]) for t in rows} for rows in (a[1], b[1])]
        labels = sorted(lrow["readings"].keys() | rrow["readings"].keys())
        deltas = {}
        for quantity in ("value", "normalized"):
            values = {}
            for label in labels:
                before, after = (row["readings"].get(label, {}).get(quantity) for row in (lrow, rrow))
                values[label] = after - before if before is not None and after is not None else None
            deltas[quantity] = values
        games.append(dict(game=name, seed=lrow["seed"], first=host_reading(lrow, a[1]), second=host_reading(rrow, b[1]),
                          raw_deltas=deltas["value"], normalized_deltas=deltas["normalized"], issued_actions=match_frames(*issued),
                          acknowledged_inputs=match_frames(a[2], b[2]), opening_camera=compare_photos(a, b)))
    return dict(**{k: left[k] for k in fields}, first_platform=left["platform"], second_platform=right["platform"],
                first_report=left_audit["report_sha256"], second_report=right_audit["report_sha256"],
                games=games)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("first", "second", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    save(args.output, compare(args.first, args.second))
