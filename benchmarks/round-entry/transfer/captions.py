"""Replay the same labeled JPEGs against two builds using each build's own visual reader."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from PIL import Image, ImageDraw, ImageFont, __version__ as pillow


DEVELOPMENT = ("default", "Arial.ttf", "Arial Bold.ttf", "Courier New Bold.ttf", "Verdana.ttf", "Helvetica.ttc")
OTHER = ("Andale Mono.ttf", "Futura.ttc", "Tahoma.ttf", "Comic Sans MS.ttf", "Monaco.ttf", "Avenir.ttc")
SINGLE = ("Press SPACE to start", "Press ENTER to start", "Press Space to start", "Press Enter to start",
          "Space", "Enter", "SPACE", "ENTER")
MULTIPLE = ("SPACE or ENTER", "Press SPACE  ENTER", "Space or Enter")
NEITHER = ("Press", "SCORE", "STAGE", "Ready", "START", "Timer", "RESET", "Pause")


def caption(text, font):
    image = Image.new("RGB", (640, 400), "#152e4e")
    ImageDraw.Draw(image).text((320, 200), text, fill="#f6edd4", font=font, anchor="mm")
    stream = BytesIO()
    image.save(stream, "JPEG", quality=93)
    return stream.getvalue()


def assess(files, folder):
    manifest, rows = {}, []
    for name in files:
        path = folder / name
        if not path.exists():
            path = folder / "Supplemental" / name
        manifest[name] = pillow if name == "default" else sha256(path.read_bytes()).hexdigest()
        for size in (16, 20, 24, 28, 32):
            font = ImageFont.load_default(size=size) if name == "default" else ImageFont.truetype(str(path), size)
            for group, prompts in (("single", SINGLE), ("multiple", MULTIPLE), ("neither", NEITHER)):
                for text in prompts:
                    jpeg = caption(text, font)
                    expected = None
                    if group == "single":
                        expected = "Space" if "space" in text.lower() else "Enter"
                    for key in ("Space", "Enter"):
                        start = perf_counter_ns()
                        accepted = key_prompt(jpeg, key)
                        elapsed = (perf_counter_ns() - start) / 1e6
                        rows.append(dict(group=group, font=name, size=size, text=text, key=key, expected=expected,
                                         accepted=accepted, ms=round(elapsed, 4), jpeg=sha256(jpeg).hexdigest()))
    primary = [r for r in rows if r["key"] == r["expected"]]
    times = sorted(r["ms"] for r in primary)
    summary = dict(correct=sum(r["accepted"] for r in primary), total=len(primary),
                   median_ms=times[len(times) // 2], p95_ms=times[(len(times)*95-1)//100])
    for key in ("single", "multiple", "neither"):
        subset = [r for r in rows if r["group"] == key and r["expected"] != r["key"]]
        summary[key] = dict(photos=len({r["jpeg"] for r in subset}),
                            false_accepts=len({r["jpeg"] for r in subset if r["accepted"]}))
    return dict(fonts=manifest, summary=summary, rows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "fonts", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from agent import key_prompt

    report = {"reader": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    for test, names in (("development", DEVELOPMENT), ("other", OTHER)):
        report[test] = assess(names, args.fonts)
        print(test, report[test]["summary"], flush=True)
    with args.output.open("x") as out:
        print(json.dumps(report, separators=(",", ":")), file=out)
