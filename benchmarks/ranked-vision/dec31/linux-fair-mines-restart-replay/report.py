"""Verify the copied Ubuntu episodes and show the effect of the registered input substitution."""

from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from play import digest, inputs_and_score, read, seal


def camera_comparison(rows, out):
    frame = 200
    rectangle = (76, 50, 448, 486)
    width, height = rectangle[2] - rectangle[0], rectangle[3] - rectangle[1]
    sheet = Image.new("RGB", (width * 2 + 40, height + 58), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=19)
    sources = {}
    for i, (arm, title) in enumerate((("gpu-joint", "Kaggle restart program"),
                                      ("gpu-joint-linux-restart", "Linux fallback program"))):
        episode = rows[arm]
        path = episode / f"camera-{frame:05d}.jpg"
        if digest(path) != read(episode / "pictures.json")[str(frame)]:
            raise ValueError("The displayed board differs from its original issuing JPEG")
        left = 12 + i * (width + 16)
        with Image.open(path) as camera:
            sheet.paste(camera.convert("RGB").crop(rectangle), (left, 42))
        draw.text((left + 4, 10), title, font=font, fill="#202020")
        sources[arm] = dict(frame=frame, sha256=digest(path), rectangle=rectangle)
    encoded = BytesIO()
    sheet.save(encoded, format="PNG")
    path = out / "boards-at-10-seconds.png"
    if not path.exists():
        with path.open("xb") as f:
            f.write(encoded.getvalue())
    if path.read_bytes() != encoded.getvalue():
        raise ValueError("The score illustration differs from the verified cameras")
    return sources


def report(registration, linux, out):
    plan = read(registration)
    scored = read(linux / "comparison.json")
    if scored["registration"] != digest(registration) or scored["original_run"] != plan["numbered"]:
        raise ValueError("The Linux result is bound to different source inputs")
    if set(scored["arms"]) != set(plan["schedule"]):
        raise ValueError("The Linux result is missing a registered arm")
    episodes, arms, programs = {}, {}, {}
    for name in plan["schedule"]:
        row = scored["arms"][name]
        episode = linux / name / row["attempt"]
        checked = inputs_and_score(episode, plan["hosts"][name], plan["intervention"])
        if (digest(episode / "verified.json") != row["verified"] or read(episode / "verified.json") != checked
                or any(row.get(k) != v for k, v in checked.items() if k != "files")):
            raise ValueError(f"The synchronized evidence differs from the registered result for {name}")
        actual = {}
        turns = [json.loads(l) for l in (episode / "turns.jsonl").read_bytes().splitlines()]
        for t in turns:
            ack = t["delivery"]
            if ack.get("ok") and t["reply"]["tool"] != "skip":
                effect = ack["frame"]
                if not t["frame"] <= ack["run_frame"] <= ack["received_frame"] < effect or effect in actual:
                    raise ValueError("Missing or conflicting effect grid for an applied program")
                actual[effect] = [t["reply"]["tool"], t["reply"]["params"]]
        readings = [json.loads(l) for l in (episode / "readings.jsonl").read_bytes().splitlines()]
        if max(r["best_value"] for r in readings if r["best_value"] is not None) != checked["raw"]:
            raise ValueError("The externally recorded best score differs from the receipt")
        episodes[name], programs[name] = episode, actual
        arms[name] = {k: row[k] for k in ("seed", "seconds", "raw", "capped", "missed_slots", "expected_non_skip",
                                         "exact_effect_non_skip", "missing_or_changed_effects", "additional_effects",
                                         "state_before_restart", "first_playing_in_window", "peak_before_next_parent",
                                         "browser", "renderer", "opening", "verified")}
    left, right = (programs[n] for n in ("gpu-joint", "gpu-joint-linux-restart"))
    changed = sorted(f for f in left.keys() | right.keys() if left.get(f) != right.get(f))
    frame = plan["intervention"]["effect_frame"]
    if (changed != [frame] or left[frame] != plan["intervention"]["original"]
            or right[frame] != plan["intervention"]["replacement"]):
        raise ValueError("The two delivered schedules differ beyond the registered substitution")
    out.mkdir(parents=True, exist_ok=True)
    sheets = camera_comparison(episodes, out)
    summary = dict(registration=digest(registration), numbered=scored["original_run"],
                   reference_archives=dict(gpu=plan["gpu_archive"], linux=plan["local_archive"]),
                   platform=scored["platform"], python=scored["python"], arms=arms,
                   substitution=plan["intervention"], observed_different_effect_grids=changed, camera_sources=sheets)
    seal(out / "measurement.json", summary)
    return summary


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("registration", "linux", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    summary = report(args.registration, args.linux, args.output)
    print({name: row["raw"] for name, row in summary["arms"].items()})
