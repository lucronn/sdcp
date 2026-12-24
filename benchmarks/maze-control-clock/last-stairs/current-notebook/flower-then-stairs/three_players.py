"""Show the actual final decisions of the three participants on the registered Mac boards."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from film import closeup, font, DIM, GOLD, GREEN, INK
from january_archive import restore
from measure import rows_by_frame
sys.path.insert(0, str(HERE.parent))
from pack_pair import digest


def read(path):
    return json.loads(path.read_bytes())


def camera_frame(title, clock, subtitle, panels, caption):
    canvas = Image.new("RGB", (1280, 720), "#101b24")
    draw = ImageDraw.Draw(canvas)
    draw.text((28, 20), title, font=font(44, True), fill=INK)
    draw.text((1252, 33), clock, font=font(28, True), fill=INK, anchor="ra")
    draw.text((28, 89), subtitle,
              font=font(23), fill=DIM)
    for i, (label, img, shown, live, key) in enumerate(panels):
        x = 28 + 414 * i
        draw.text((x, 161), label, font=font(27, True), fill=INK)
        canvas.paste(img, (x, 211))
        if shown:
            draw.text((x, 477), f"{shown['score']} points", font=font(32, True), fill=GREEN)
            detail = (f"Floor {shown['floor']}  ×  {shown['nutrients']} nutrients"
                      if live else "Last visible score")
            draw.text((x, 531), detail, font=font(21), fill=DIM)
        draw.text((x + 394, 485), key, font=font(21, True), fill=GOLD, anchor="ra")
    draw.text((28, 638), caption, font=font(27), fill=INK)
    return canvas.tobytes()


def frames(board, assets, records):
    from agent import dungeon_scene

    old = records["stair"][board]
    third = records["flower"][board]
    assert old["valid_comparison"] and third["valid_comparison"] and old["date"] == third["date"]
    assert old["comparison"]["release"] == third["comparison"]["release"]
    mac = records["stair_archives"][board]
    delta = records["flower_archives"][board]
    assert mac["asset"] == delta["baseline"] and mac["sha256"] == delta["baseline_sha256"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for entry, folder in ((mac, work / "original"), (delta, work / "third")):
            archive = assets / entry["asset"]
            assert digest(archive) == entry["sha256"]
            folder.mkdir()
            subprocess.run(["tar", "--zstd", "-xf", archive, "-C", folder], check=True)
        folders = [work / "original" / (board + suffix) for suffix in ("-released", "-trial")]
        folders.append(work / "third" / (board + "-trial"))
        restore(folders[0], folders[2])
        logs = [rows_by_frame(folder) for folder in folders]
        assert all(len(turns) == 599 for turns in logs)
        differing = [f for f in logs[0] if len({(v[f]["tool"], json.dumps(v[f]["params"], sort_keys=True))
                                                for v in logs}) > 1]
        first = min(differing) if differing else None

        @lru_cache(maxsize=18)
        def picture(path):
            data = path.read_bytes()
            assert path.stem == sha256(data).hexdigest()
            return closeup(path).resize((396, 248), Image.Resampling.LANCZOS), dungeon_scene(data)[1]

        titles = ("Current contestant", "Stairs first", "Flower, then stairs")
        start, end = 2300, 2396
        previous = [None] * 3
        for frame in range(start, end + 1, 4):
            panels = []
            for i, (folder, turns) in enumerate(zip(folders, logs)):
                row = turns[frame]
                img, hud = picture(folder / "decision-pictures" / (row["image_sha256"] + ".jpg"))
                live = hud.get("score") is not None
                if live:
                    assert hud["score"] == hud["floor"] * hud["nutrients"]
                    assert row["hud"]["score"] == hud["score"]
                    previous[i] = hud
                key = (row.get("key") or "Wait").removeprefix("Arrow")
                panels.append((titles[i], img, previous[i], live, key))
            if first is None:
                caption = "All three players made the same moves on this board."
            elif frame < first:
                caption = "All three have made the same moves so far."
            elif frame == first:
                arrows = [(turns[frame].get("key") or "wait").removeprefix("Arrow").lower()
                          for turns in logs]
                caption = "At the first split they choose " + ", ".join(arrows[:2]) + " and " + arrows[2] + "."
            elif frame == end:
                caption = "End of the two-minute game."
            else:
                caption = "Points are the floor number multiplied by nutrients collected."
            hold = 14 if frame == start else 23 if frame == first else 18 if frame == end else 2
            yield camera_frame(board.title() + " practice maze", f"{frame/20:.1f} / 120 s",
                               "Yellow is the player. Pink flowers add nutrients. Blue stairs add a floor.",
                               panels, caption), hold


def write_video(output, pictures):
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
               "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
               "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", output]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for image, hold in pictures:
            for _ in range(hold):
                encoder.stdin.write(image)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding the maze cameras failed")


def render(source, assets, records, output):
    sys.path.insert(0, str(source.resolve()))
    write_video(output, (shot for board in ("october", "may", "november")
                         for shot in frames(board, assets, records)))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("source", "assets", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    baseline = read(HERE.parent / "completed-pairs.json")
    originals = read(HERE.parent / "archives.json")
    boards = ("october", "may", "november")
    records = {
        "stair": {b: read(HERE.parent / ("mac-" + b + ".json")) for b in boards},
        "flower": {b: read(HERE / ("mac-" + b + ".json")) for b in boards},
        "stair_archives": {b: originals[baseline[b]["mac"]["archive"]] for b in boards},
        "flower_archives": read(HERE / "mac-deltas.json"),
    }
    render(a.source, a.assets, records, a.output)
