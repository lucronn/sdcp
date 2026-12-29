"""Render a camera-only comparison of two frozen readers on Apricot Avenue."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


SIZE, FPS, FREEZE = (1360, 960), 20, 80
PAPER, INK, SUB = "#f6f7fa", "#101f35", "#445773"
BLUE, GREEN, YELLOW = "#244bd4", "#00705f", "#ffdc38"
BEFORE = "0ae3acd2276803cbd830bd29bd5aad3a50e26875fe46eb5d672f1fc3550785f4"
AFTER = "d22708f2bcc512ade4b757b4a2a2e0ef5e5bc3e808b1131c6b5706707cc636fb"
REGISTRATION = "c47fefa937fee613bdbcca649850c842913f860b87786522e9e1be5ef0b6374c"
RESULTS = "860eaf90dcf54e408b6edecc59078bc74462ffe0959163120a18482fa659ecea"


def checked(path, pin):
    with path.open("rb") as stream:
        data = stream.read(1_048_577)
    assert len(data) <= 1_048_576 and sha256(data).hexdigest() == pin, path
    return data


def readers(benchmarks, kit, before, after, build):
    old = json.loads(checked(benchmarks / "unseen-roads/repair/build.json", BEFORE))
    new = json.loads(checked(build, AFTER))
    assert new["parent"] == old["notebook"]
    assert new["files"].keys() == old["files"].keys()
    assert [k for k, v in new["files"].items() if v != old["files"][k]] == ["moving_lanes.py"]
    for folder, manifest in ((before, old), (after, new)):
        for name, pin in manifest["files"].items():
            checked(folder / name, pin)
    # Only moving_lanes differs. Both copies import the same verified helpers.
    sys.path[:0] = [str(before), str(kit)]
    return [run_path(str(folder / "moving_lanes.py")) for folder in (before, after)]


def capture(reader, player, first, last):
    """Read the final masks during offline calibration, including any curb filtering."""
    calls = []

    def trace(frame, event, value):
        if frame.f_code is reader["road_pieces"].__code__:
            if event == "return":
                local = frame.f_locals
                # A rightward crossing transposes the camera. Restore screen orientation.
                assert local["left"] == 0 and local["right"] == 400
                mask = local["mask"].T.copy()
                result = dict(x=[local["top"], local["bottom"]], pitch=float(local["pitch"]),
                              tested=mask.size, matched=int(mask.sum()), pieces=len(value),
                              spans=[[int(a), int(b)] for a, b in local["spans"]],
                              mask_sha256=sha256(mask.tobytes()).hexdigest())
                calls.append((local["picture"], result, mask))
            return trace

    previous = sys.gettrace()
    try:
        sys.settrace(trace)
        accepted = player.calibrate(first, last)
    finally:
        sys.settrace(previous)
    (current, result, mask), (prior, _, _) = calls
    assert current is last and prior is first
    return accepted, result, mask


def compare(archive, versions):
    plan = json.loads(checked(archive / "registration.json", REGISTRATION))
    results = json.loads(checked(archive / "results.json", RESULTS))
    assert results["registration"] == REGISTRATION
    card = results["games"]["kite"]["players"]["trial"]
    assert plan["books"]["trial"] == card["notebook"] and card["active"] == 0
    folder = archive / "pairs/kite-trial"
    pin = card["evidence"]["pictures.json"]
    shots = json.loads(checked(folder / "pictures.json", pin))
    assert len(shots) == card["steps"] == 149 and card["pictures"] == 596
    info = shots[0]["info"]
    size = info["width"], info["height"]
    assert size == (640, 400) and info["fps"] == FPS and info["grid_frames"] == 4
    binding = [r["road_instructions"](info["controls"], info["description"]) for r in versions]
    assert binding[0] == binding[1] == ("ArrowRight", "yellow")
    clip, masks, evidence = [], [], []
    found = [0, 0]
    for index, shot in enumerate(shots, 1):
        tick = index * 4
        assert shot["frame"] == tick and len(shot["recent"]) == 4
        assert shot["recent"][-1][1] == shot["image"]
        samples = []
        for offset, (seconds, key) in enumerate(shot["recent"], tick - 3):
            assert seconds == offset / FPS
            samples.append(checked(folder / "pictures" / (key + ".jpg"), key))
        if tick <= FREEZE:
            clip.extend(samples)
        for i, reader in enumerate(versions):
            player = reader["RoadCrossing"](*binding[i])
            first = reader["road_picture"](samples[0], size, binding[i][0])
            last = reader["road_picture"](samples[-1], size, binding[i][0])
            if tick == FREEZE:
                accepted, record, mask = capture(reader, player, first, last)
                masks.append(Image.fromarray(mask).convert("L"))
                evidence.append(record)
            else:
                accepted = player.calibrate(first, last)
            found[i] += int(accepted)
    old, new = evidence
    assert old["x"] == new["x"] and masks[0].size == masks[1].size == (54, 400)
    assert old["pieces"] == 0 and new["pieces"] == 1 and found == [0, len(shots)]
    for record, count in zip(evidence, found):
        record["identified"] = count
    data = dict(registration=REGISTRATION, results=RESULTS, pictures=pin, checked=card["pictures"],
                checks=len(shots), freeze=FREEZE, image=sha256(clip[-1]).hexdigest(),
                before_build=BEFORE, after_build=AFTER, before=old, after=new)
    return data, clip, masks


def scenes(fonts, data, clip, masks):
    def font(size, face="dm-sans-bold"):
        return ImageFont.truetype(str(fonts / (face + ".ttf")), size)

    title, heading, body = font(52), font(34), font(29, "dm-sans")
    label, number = font(25, "barlow-semibold"), font(68)
    left, right = data["after"]["x"]
    (start, stop), = data["after"]["spans"]
    top = (start + stop) // 2 - 40
    assert 0 <= top <= 320

    def text(x, y, caption, face, color=INK, width=1280, anchor="ls"):
        if face.getlength(caption) > width:
            raise ValueError(caption)
        draw.text((x, y), caption, font=face, fill=color, anchor=anchor)

    def header(headline, status):
        text(40, 53, "SDCP    /    APRICOT AVENUE", label, BLUE)
        text(1320, 53, status, label, SUB, 650, "rs")
        text(38, 128, headline, title)

    def detail(strip):
        return strip.crop((0, top, 54, top + 80)).resize((270, 400), Image.Resampling.NEAREST)

    for tick, jpeg in enumerate(clip, 1):
        frame = Image.new("RGB", SIZE, PAPER)
        draw = ImageDraw.Draw(frame)
        header("Why did the reader miss the yellow cat?", f"CAMERA REPLAY    /    1×    /    {tick/FPS:.2f} s")
        with Image.open(BytesIO(jpeg)) as image:
            camera = image.convert("RGB")
        frame.paste(camera.resize((960, 600), Image.Resampling.LANCZOS), (40, 184))
        box = (40 + round(1.5 * left), 184 + round(1.5 * top),
               40 + round(1.5 * right), 184 + round(1.5 * (top + 80)))
        draw.rectangle(box, outline="white", width=6)
        draw.rectangle(box, outline=BLUE, width=3)
        text(1040, 256, "LEFT CURB    /    5×", label, BLUE, 280)
        frame.paste(detail(camera.crop((left, 0, right, 400))), (1040, 283))
        text(40, 869, "The first step is finding the cat on the curb.", heading)
        text(40, 916, "The reader looks for one small yellow shape in two pictures taken 0.15 seconds apart.", body, SUB)
        yield frame, 1

    strips = [camera.crop((left, 0, right, 400))]
    strips.extend(Image.composite(Image.new("RGB", mask.size, YELLOW),
                                  Image.new("RGB", mask.size, INK), mask) for mask in masks)
    old, new = data["before"], data["after"]
    span = max(b - a for a, b in old["spans"])
    assert span > old["pitch"] and stop - start < new["pitch"]
    for revised in (False, True):
        frame = Image.new("RGB", SIZE, PAPER)
        draw = ImageDraw.Draw(frame)
        headline = ("The new reader filters out the usual curb color" if revised
                    else "The old reader counted pavement as yellow")
        header(headline, f"FREEZE FRAME    /    {FREEZE/FPS:.2f} s")
        text(40, 181, "Yellow shows which pixels each reader kept. The boxes mark the same enlarged area.", body, SUB)
        captions = (f"{old['tested']:,} pixels checked", f"{old['matched']:,} yellow pixels",
                    f"{new['matched']:,} yellow pixels")
        for i, label_text in enumerate(("Camera", "Before", "After")):
            if i == 2 and not revised:
                break
            x = 40 + 440 * i
            ink = (INK, BLUE, GREEN)[i]
            text(x, 260, label_text, heading, ink, 400)
            frame.paste(strips[i], (x, 286))
            frame.paste(detail(strips[i]), (x + 104, 286))
            draw.rectangle((x - 3, 283 + top, x + 56, 368 + top), outline=BLUE, width=3)
            draw.line((x + 57, 283 + top, x + 103, 286), "#8d9fbc", 2)
            draw.line((x + 57, 368 + top, x + 103, 685), "#8d9fbc", 2)
            text(x, 737, captions[i], body, ink, 400)
        if not revised:
            text(920, 393, f"{span} pixels", number, BLUE, 400)
            text(920, 444, "tall", heading, BLUE)
            text(920, 531, "The yellow strip runs", body, INK, 400)
            text(920, 572, "almost the full height", body, INK, 400)
            text(920, 613, "of the screen.", body, INK, 400)
            text(40, 842, "The reader grouped the cat and the sidewalk together.", heading)
            text(40, 895, "It rejected the whole strip because it was too tall to be the cat.", body, SUB)
        else:
            text(40, 842, f"The cat stands out as a shape {stop - start} pixels tall.", heading)
            text(40, 895, f"The new reader found the cat in all {data['checks']} camera checks. The old reader missed every one.",
                 body, SUB)
        yield frame, 130 if revised else 110


def render(benchmarks, kit, archive, before, after, build, output):
    versions = readers(benchmarks, kit, before, after, build)
    data, clip, masks = compare(archive, versions)
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "spotlight.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(movie)]
        total = 0
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for frame, repeat in scenes(benchmarks.parent / "site/fonts", data, clip, masks):
                rgb = frame.tobytes()
                for _ in range(repeat):
                    encoder.stdin.write(rgb)
                total += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        assert total == FPS * 16
        data.update(size=SIZE, fps=FPS, frames=total, seconds=total / FPS,
                    bytes=movie.stat().st_size, sha256=sha256(movie.read_bytes()).hexdigest())
        output.hardlink_to(movie)
    return data


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "archive", "before", "after", "build", "output"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode) or args.output.exists():
        cli.error("Use python -I -B with assertions and a fresh output path")
    print(json.dumps(render(**vars(args)), indent=2, allow_nan=False))
