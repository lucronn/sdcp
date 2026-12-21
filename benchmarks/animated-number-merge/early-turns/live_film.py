"""Render matching gateway timestamps from the second and third six-minute runs."""

import argparse
import gzip
import json
import sys
from pathlib import Path

from PIL import ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from movie import DIM, canvas, font, selected_images, video_writer


def render(study, recovery, early, output):
    result = json.loads((study / "comparison.json").read_bytes())
    runs = []
    for role in ("recovery", "early"):
        with gzip.open(study / role / "boards.jsonl.gz", "rt") as stream:
            runs.append({r["frame"]: r for r in map(json.loads, stream)})
    both = sorted(runs[0].keys() & runs[1].keys())
    assert both[0] == 4 and both[-1] >= 7192
    frames = [both[0]] * 24 + [f for f in both if (f - 4) % 24 == 0] + [both[-1]] * 84
    first = result["first_recovery_vs_early_control"]
    pivot = first["frame"] if first and first["identical_picture"] else None
    base = canvas(
        "2048 on the same six-minute clock",
        "Both read the screen. The trial can send an arrow while the tiles are moving.",
        "Wait for the grid",
        "Early-arrow trial",
    )
    comparison = None
    if pivot is not None:

        def label(action):
            return (
                "waits"
                if action[0] == "skip"
                else "presses " + action[1]["key"].removeprefix("Arrow")
            )

        subtitle = "At this moment both notebooks received the same picture."
        replay = result["first_counterfactual_control"]["recovery"]
        if (
            replay
            and replay["frame"] == pivot
            and replay.get("earlier_ms_on_recovery_tape")
        ):
            direction = replay["replayed"][1]["key"].removeprefix("Arrow")
            subtitle = f"Both received this picture. The grid player pressed {direction} {replay['earlier_ms_on_recovery_tape']} ms later."
        comparison = canvas(
            "The first different control",
            subtitle,
            "Grid player   " + label(first["left"]),
            "Trial   " + label(first["right"]),
        )
        idx = next(i for i, f in enumerate(frames) if f >= pivot)
        frames[idx:idx] = [pivot] * 64
    seq = result["arrow_sequence"]
    caption = f"The trial sent {result['acknowledged_early_arrows']} acknowledged early arrows."
    if (
        seq["matching_arrow_prefix"] == seq["recovery_arrows"]
        and seq["early_arrows"] > seq["recovery_arrows"]
    ):
        gain = (
            seq["last_matching_recovery_frame"] - seq["last_matching_early_frame"]
        ) / 20
        caption = f"The same {seq['recovery_arrows']} arrows, {gain:g} seconds sooner. The trial sent {seq['early_arrows'] - seq['recovery_arrows']} more."
    finish = canvas(
        "What the game showed at six minutes",
        caption,
        f"Grid player   {result['recovery']['score']:,} points",
        f"Early trial   {result['early']['score']:,} points",
    )
    shots = [
        selected_images(archive, set(frames), decisions_only=True)
        for archive in (recovery, early)
    ]
    with video_writer(output) as stream:
        for frame in frames:
            scene = (
                finish if frame == both[-1] else comparison if frame == pivot else base
            )
            page = scene.copy()
            page.paste(shots[0][frame], (141, 166))
            page.paste(shots[1][frame], (760, 166))
            elapsed = frame / 20
            ImageDraw.Draw(page).text(
                (640, 687),
                f"{int(elapsed) // 60}:{elapsed % 60:04.1f} game time  •  Replay at 24×",
                font=font(19),
                fill=DIM,
                anchor="mm",
            )
            stream.write(page.tobytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("study", "recovery", "early", "output"):
        p.add_argument(name, type=Path)
    render(**vars(p.parse_args()))
