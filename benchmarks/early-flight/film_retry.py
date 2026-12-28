"""Compare a retry on two organizer recordings of the same one-minute flight.

python3 -B film_retry.py pack STUDY COURSE_LICENSE retry.zip
python3 -B film_retry.py render retry.zip SITE_FONTS retry.mp4

STUDY contains comparison.json, freeze.json and pairs/july14-{parent,trial}.
SITE_FONTS is the site's fonts directory. Rendering needs Pillow and ffmpeg.
"""

from argparse import ArgumentParser, RawDescriptionHelpFormatter
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from PIL import Image, ImageDraw, ImageFont


FREEZE = "d97092f35b067bed1e4cf6bf476e715efde40dc1add9debe7e7885618ee2fcdd"
LICENSE = "2fdc0d9c583d9c2bb775c55adcba3184dbfc146a79ea3bb0686049bb488f8374"
ROLES = ("parent", "trial")
SIZE = 928, 840
FPS = 20
START, LOSS, RETRY = 488, 524, 532


def file_hash(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def checked(data, key):
    assert sha256(data).hexdigest() == key
    return data


def load_pair(read):
    plan = json.loads(checked(read("freeze.json"), FREEZE))
    result = json.loads(read("comparison.json"))
    assert result["freeze_sha256"] == FREEZE
    pair = result["games"]["july14"]
    change = pair["first_different_action"]
    assert change["decision"] == RETRY and change["same_camera"] and change["earlier_cameras_match"]
    assert change["first_changed_picture"] == 537
    assert pair["target_requests"] == [RETRY]
    pictures, actions = {}, {}
    for role in ROLES:
        card = pair[role]
        assert card["notebook"] == plan["players"][role]["notebook"] and card["seed"] == 1069735682
        assert (card["frames"], card["decisions"], card["receipts"], card["rendered"]) == (1196, 299, 298, 1200)
        assert not any(card["failures"].values()) and card["max_reply_ms"] < 200
        assert card["total"] == sum(card["peaks"]) and card["peaks"][2] == 0
        evidence = card["evidence"]
        packets = json.loads(checked(read(role + "/pictures.json"), evidence["pictures.json"]))
        rows = checked(read(role + "/turns.jsonl"), evidence["turns.jsonl"])
        frames, turns = {}, {}
        for tick, packet, line in zip(range(4, 1200, 4), packets, rows.splitlines(), strict=True):
            row = json.loads(line)
            assert tick == packet["frame"] == row["frame"] and row["seconds"] == tick / FPS
            assert row["image_sha256"] == packet["image"] == packet["recent"][-1][1]
            if tick > 4:
                ack = row["previous"]
                assert ack["ok"] and ack["tool"] == turns[tick - 4][0] and ack["frame"] == tick
                assert tick - 4 <= ack["run_frame"] <= ack["received_frame"] < tick
            for f, (seconds, key) in zip(range(tick - 3, tick + 1), packet["recent"], strict=True):
                assert seconds == f / FPS
                frames[f] = key
            turns[tick] = row["tool"], row["params"]
        for life, peak in zip(card["lives"], card["peaks"], strict=True):
            assert [c["score"] for c in life["changes"]] == list(range(peak + 1))
            assert all(frames[c["frame"]] == c["jpeg"] for c in life["changes"])
        pictures[role], actions[role] = frames, turns
    assert all(pictures["parent"][f] == pictures["trial"][f] for f in range(1, RETRY + 1))
    assert all(actions["parent"][f] == actions["trial"][f] for f in range(4, RETRY, 4))
    assert all(actions["parent"][f] == ("skip", {}) for f in range(LOSS, 1200, 4))
    assert pair["parent"]["peaks"] == pair["trial"]["peaks"][:3]
    life = pair["trial"]["recoveries"][2]
    assert life["life"] == 4 and life["request"] == RETRY and life["receipt"]["ok"]
    assert life["title"] == 537 and life["launch"] == 540 and life["zero"] > life["launch"]
    assert life["zero"] == pair["trial"]["lives"][3]["changes"][0]["frame"]
    for tick in (START, RETRY, life["launch"]):
        assert actions["trial"][tick] == ("press_key", {"key": "Space"})
    return pair, pictures


def sources(study, name):
    role, slash, leaf = name.partition("/")
    if slash:
        return study / "pairs" / ("july14-" + role) / leaf
    return study / role


def pack(args):
    def read(name):
        return sources(args.study, name).read_bytes()

    def add(name, data, compression=ZIP_STORED):
        archive.writestr(ZipInfo(name), data, compress_type=compression)

    pair, pictures = load_pair(read)
    license_text = checked(args.license.read_bytes(), LICENSE)
    keys = {}
    for tick, _, _ in timeline(pair):
        for role in ROLES:
            keys[pictures[role][tick]] = role
    # Include both original counter readings behind every confirmed score change.
    for role in ROLES:
        for life in pair[role]["lives"]:
            for change in life["changes"]:
                for f in (change["frame"], change["frame"] + 1):
                    keys[pictures[role][f]] = role
    with ZipFile(args.output, "x") as archive:
        add("LICENSE", license_text, ZIP_DEFLATED)
        for name in ("freeze.json", "comparison.json"):
            add(name, read(name), ZIP_DEFLATED)
        for role in ROLES:
            for name in ("pictures.json", "turns.jsonl"):
                add(role + "/" + name, read(role + "/" + name), ZIP_DEFLATED)
        for key, role in sorted(keys.items()):
            data = read(role + "/pictures/" + key + ".jpg")
            add("pictures/" + key + ".jpg", checked(data, key))
    return {"distinct_jpegs": len(keys)}


def timeline(pair):
    """Both camera panels always use the same SDK tick, including on stills."""
    recovery = pair["trial"]["recoveries"][2]
    launch, zero = recovery["launch"], recovery["zero"]
    assert pair["trial"]["peaks"] == [0, 5, 0, 2, 7]
    _, first, second = pair["trial"]["lives"][3]["changes"]
    first_gate = first["frame"]
    holds = {START: 28, LOSS: 30, RETRY: 40, launch: 33}
    for tick in range(START, zero):
        if tick < LOSS:
            text = "Both players press Space to start their third flight."
        elif tick < RETRY:
            text = "Less than two seconds later, both finish with zero."
        elif tick < launch:
            text = "Only the revised player presses Space to retry."
        else:
            text = "The title returns. A second press starts the next flight."
        yield tick, 1 + holds.get(tick, 0), text
    # Sample the longer flight at 10 Hz, keeping the approach and the scored passage.
    for tick in range(zero, min(first_gate, zero + 42), 2):
        yield tick, 2, "The earlier player stays on Game Over."
    for tick in range(max(zero + 42, first_gate - 44), first_gate, 2):
        yield tick, 2, "The revised player approaches a gate."
    for tick in range(first_gate, first_gate + 12, 2):
        yield tick, 2, "The revised player clears the first gate."
    yield first_gate + 12, 24, "The revised player clears the first gate."
    yield second["frame"] + 2, 42, "The fourth flight adds two gates."
    yield 1196, 80, "The last flight scored 7. All five flights together scored 14."


def status(card, tick):
    if tick == 1196:
        return f'{card["total"]} gates total'
    if tick == START or any(r["launch"] == tick or r["request"] == tick for r in card["recoveries"]):
        return "Space"
    if tick >= RETRY and len(card["lives"]) == 3:
        return "No input"
    if tick >= RETRY and tick < card["recoveries"][2]["title"]:
        return "Retry sent"
    number = sum(title["start"] <= tick for title in card["titles"])
    return f"Flight {number}"


def layout(fonts):
    background = Image.new("RGB", SIZE, "white")
    ink, sub, blue = "#172e47", "#425b72", "#174dc9"
    title = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 36)
    label = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 24)
    timer = ImageFont.truetype(str(fonts / "barlow-semibold.ttf"), 38)
    note = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 21)
    draw = ImageDraw.Draw(background)
    draw.text((44, 40), "Restarting after Game Over", font=title, fill=ink, anchor="lm")
    draw.line((44, 76, 884, 76), fill="#cbd6e1")
    draw.text((44, 105), "Earlier player", font=label, fill=ink, anchor="lm")
    draw.text((484, 105), "Revised player", font=label, fill=blue, anchor="lm")

    def panel(archive, pair, pictures, tick, caption):
        canvas = background.copy()
        draw = ImageDraw.Draw(canvas)
        draw.text((884, 40), f"{tick / FPS:.2f} s", fill=ink, font=timer, anchor="rm")
        for role, x in zip(ROLES, (44, 484)):
            key = pictures[role][tick]
            raw = checked(archive.read("pictures/" + key + ".jpg"), key)
            with Image.open(BytesIO(raw)) as jpeg:
                assert jpeg.size == (928, 696)
                canvas.paste(jpeg.crop((264, 34, 664, 634)), (x, 134))
            action = status(pair[role], tick)
            draw.text((x + 400, 105), action, fill=sub, font=note, anchor="rm")
        assert draw.textlength(caption, font=label) < SIZE[0] - 60
        draw.text((SIZE[0] // 2, 785), caption, font=label, fill=ink, anchor="mm")
        return canvas.tobytes()

    return panel


def render(args):
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", "-metadata", "comment=Practice game © 2026 Priyanshu Sharma (MIT)",
               str(args.output)]
    panel = layout(args.fonts)
    frames = 0
    with ZipFile(args.archive) as archive:
        checked(archive.read("LICENSE"), LICENSE)
        pair, pictures = load_pair(archive.read)
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for tick, repeat, text in timeline(pair):
                image = panel(archive, pair, pictures, tick, text)
                for _ in range(repeat):
                    encoder.stdin.write(image)
                frames += repeat
    if encoder.returncode:
        raise SystemExit(encoder.returncode)
    return dict(frames=frames, fps=FPS, license=LICENSE, archive=file_hash(args.archive),
                totals={role: pair[role]["total"] for role in ROLES})


def main():
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    modes = cli.add_subparsers(required=True)
    for action, fields in ((pack, ("study", "license")), (render, ("archive", "fonts"))):
        mode = modes.add_parser(action.__name__)
        mode.set_defaults(action=action)
        for field in (*fields, "output"):
            mode.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Use a new output file and enable assertions")
    summary = args.action(args)
    print(json.dumps(dict(summary, sha256=file_hash(args.output), bytes=args.output.stat().st_size)))


if __name__ == "__main__":
    main()
