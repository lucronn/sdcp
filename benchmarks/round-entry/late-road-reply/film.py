"""Render the delayed Parcel Dash hop from the two archived live gateway runs."""
from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import live

CANDIDATE = "126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293"
LIVE_REPORT = "a4af529f84fa077949c9e312a3c3ce13ef1c46f4ae5623491a2f4919b7546776"
FORMAT_HELPER = "e86835a808818291f57ff2fbb4dd33d5cb414ccc6026861e98672c61c6760e1e"
FPS = 20
SIZE = 1280, 720
BACKGROUND, LINE, INK, MUTED = "#102227", "#365055", "#F8F6ED", "#BECBC8"
ACCENTS = {"parent": "#F1B690", "candidate": "#88E3C5"}
LABELS = {"parent": "Revision 33", "candidate": "Revision 34"}


def turns(folder):
    timeline, decisions = {}, {}
    ledger = live.read(folder / "pictures.json")
    requests = (folder / "camera-requests.jsonl").read_bytes().splitlines()
    moves = (folder / "turns.jsonl").read_bytes().splitlines()
    for packet, request, move in zip(ledger, requests, moves, strict=True):
        obs, reply = json.loads(request), json.loads(move)
        frame = packet["frame"]
        live.require(frame == obs["frame"] == reply["frame"] and frame not in decisions, "Invalid frame")
        decisions[frame] = dict(tool=reply["tool"], params=reply["params"], receipt=obs["fields"]["last_action"],
                                held=packet["held"]["keys"], program=obs["fields"]["program"])
        for t, key in [*obs["history"], *packet["recent"]]:
            tick = round(t*FPS)
            live.require(t == tick/FPS and timeline.setdefault(tick, key) == key, "Conflicting picture times")
    live.require(set(timeline) == set(range(1, 597)), "A live camera is incomplete")
    return dict(pictures=timeline, decisions=decisions, grid=sorted(decisions))


def verify(args, root):
    """Replay the original score and receipt referee before selecting any footage."""
    cardfile = args.evidence / "live.json"
    live.require(live.digest(cardfile) == LIVE_REPORT, "Different scored run")
    report = live.read(cardfile)
    live.require(report["registration"] == live.REGISTRATION and report["delay_seconds"] == live.DELAY_S,
                 "Different game or gateway intervention")
    archive = args.evidence / "live-pictures.tar.xz"
    meta = report["archive"]
    live.require(live.digest(archive) == meta["sha256"] and meta["roles"] == 2 and
                 archive.stat().st_size == meta["bytes"], "Wrong live camera archive")
    sys.path.insert(0, str(args.benchmarks / "round-entry/one-key"))
    from evidence import Recordings
    restored = Recordings(args.benchmarks).restore(archive, live.ROLES, root)
    live.require(restored == meta["pictures"], "Wrong restored JPEG count")
    views = {}
    for role, notebook in (("parent", live.PARENT), ("candidate", CANDIDATE)):
        folder = root / role
        measured, _ = live.grade(args.benchmarks, args.kit, folder, notebook)
        live.require(report["players"][role] == measured, f"Changed {role} grade")
        views[role] = dict(turns(folder), folder=folder, grade=measured)
    parent, revised = (views[r] for r in live.ROLES)
    a, b = parent["decisions"], revised["decisions"]
    live.require(a.keys() == b.keys() and parent["grade"]["browser"] == revised["grade"]["browser"], "Unmatched pair")
    first = next((f for f in parent["grid"] if (a[f]["tool"], a[f]["params"]) != (b[f]["tool"], b[f]["params"])), None)
    live.require(first is not None and a[first]["tool"] == "skip" and b[first]["params"] == live.HOP
                 and b[first]["tool"] == "press_key", "A resumed candidate hop was not observed")
    ack = next(f for f in revised["grid"] if f > first)
    live.require(a[ack]["receipt"]["tool"] == "skip" and a[ack]["held"] == []
                 and b[ack]["receipt"]["tool"] == "press_key" and b[ack]["receipt"]["ok"] is True
                 and b[ack]["held"] == ["ArrowUp"] and any(step.get("keys") == ["ArrowUp"]
                     and step["start_frame"] == ack and step["end_frame"] == ack+1 for step in b[ack]["program"]),
                 "The changed hop lacks a delivered key program")
    left, right = (v["grade"]["late_receipt"] for v in (parent, revised))
    sent, delivered = left["sent"], left["effective"]
    live.require((sent, delivered) == (right["sent"], right["effective"]) == (104, 112)
                 and report["common_pictures"] == delivered and delivered < first < ack,
                 "Incorrect intervention frames")
    live.require(all(parent["pictures"][f] == revised["pictures"][f] for f in range(1, ack+1)),
                 "Cameras differ before the changed hop takes effect")
    for view in views.values():
        for event in view["grade"]["lamp_events"]:
            f = event["frame"]
            live.require(event["jpegs"] == [view["pictures"][f-1], view["pictures"][f]], "Wrong row evidence")
    return views, dict(requested=sent, delivered=delivered, first_difference=first, confirmed=ack,
                       source_report=live.digest(cardfile), archive=meta["sha256"])


def scenes(views, witness):
    f, effect, different, ack = (witness[k] for k in ("requested", "delivered", "first_difference", "confirmed"))
    grade = views["candidate"]["grade"]
    final_event = grade["lamp_events"][-1]["frame"]
    live.require(ack < final_event < 580, "Missing pictured progress after the resumed hop")
    start, stop = f-16, final_event+8
    milestones = {
        start: ("The white robot starts on the curb.", "Eight lamps across the top record its progress.", 42),
        f: (f"Both notebooks request a hop at frame {f}.",
            "Both ask for the Up arrow for 50 ms. The gateway adds 250 ms to this one reply in each run.", 64),
        f+4: (f"Frame {f+4} passes without a new decision.",
              "Both game clocks continue while the replies are waiting.", 32),
        effect: (f"The first hop takes effect at frame {effect}.",
                 "Both receipts show the Up arrow is down. This picture was drawn just before delivery.", 67),
        different: (f"The two decisions differ at frame {different}.",
                    "Revision 33 skips. Revision 34 requests another 50 ms hop.", 70),
        ack: (f"The gateway delivers the second hop at frame {ack}.",
              "Revision 34 has the Up arrow down. Revision 33's skip leaves all keys released.", 59),
        final_event: (f"Revision 34 reaches {grade['confirmed_rows']} of eight rows.",
                      "Two consecutive pictures confirm the lit progress lamps.", 42),
    }
    keys = sorted(milestones)
    for tick in range(start, stop+1):
        prior = keys[bisect_right(keys, tick)-1]
        title, detail, hold = milestones[prior]
        if ack+7 < tick < final_event:
            title = "The two runs continue on the same clock."
            detail = "The cameras show the same frame number. The labels count confirmed rows."
        yield tick, 4, "¼ SPEED", title, detail
        if tick in milestones:
            yield tick, hold, "PAUSED", title, detail
    rows = [views[r]["grade"]["confirmed_rows"] for r in live.ROLES]
    yield 596, 100, "FINAL PICTURE", "30-second result on Parcel Dash", (
        f"Revision 33 reached {rows[0]} of eight rows. Revision 34 reached {rows[1]}. Both ran on the same seed.")


def frame_image(faces, paint, views, tick, speed, title, detail):
    canvas = Image.new("RGB", SIZE, BACKGROUND)
    draw = ImageDraw.Draw(canvas)

    def put(x, y, message, style="body", color=INK, width=1210, right=False):
        paint(draw, faces, (x, y), message, style, color, width=width, right=right)

    put(35, 53, "One late hop in Parcel Dash", "title", width=870)
    put(1245, 46, speed, "label", MUTED, right=True, width=325)
    put(36, 94, "The gateway delays each notebook’s first hop reply by 250 ms.", "body", MUTED, width=840)
    put(1244, 95, f"{tick/FPS:.2f} s   ·   Frame {tick}", "name", right=True, width=350)
    draw.line((36, 113, 1244, 113), fill=LINE, width=2)
    for x, role in zip((36, 652), live.ROLES, strict=True):
        view = views[role]
        color = ACCENTS[role]
        rows = max((event["row"] for event in view["grade"]["lamp_events"] if event["frame"] <= tick), default=0)
        put(x, 153, LABELS[role], "name", color, 220)
        put(x+592, 154, f"{rows} / 8 rows", "name", INK, 275, right=True)
        key = view["pictures"][tick]
        path = view["folder"] / "pictures" / (key+".jpg")
        live.require(live.digest(path) == key, "Displayed frame differs from its camera")
        with Image.open(path) as source:
            live.require(source.format == "JPEG" and source.size == (640, 400), "Wrong practice camera dimensions")
            photo = source.convert("RGB").resize((592, 370), Image.Resampling.LANCZOS)
        canvas.paste(photo, (x, 174))
        grid = view["grid"]
        last = grid[bisect_right(grid, tick)-1]
        move = "Up arrow · 50 ms" if view["decisions"][last]["tool"] == "press_key" else "Skip"
        put(x, 581, f"Latest request at frame {last}", "label", MUTED, 325)
        put(x+592, 581, move, "name", color, 246, right=True)
    draw.line((36, 602, 1244, 602), fill=LINE, width=2)
    put(35, 650, title, "number")
    put(36, 690, detail, "time", MUTED)
    return canvas


def render(args):
    template = args.benchmarks / "round-entry/film.py"
    live.require(live.digest(template) == FORMAT_HELPER, "Changed font and layout helper")
    film = run_path(str(template))
    faces = film["fonts"](args.benchmarks)
    with TemporaryDirectory() as work:
        views, witness = verify(args, Path(work))
        timeline = list(scenes(views, witness))
        count = sum(n for _, n, *_ in timeline)
        live.require(35 <= count/FPS <= 65, "Unexpected excerpt length")
        args.output.parent.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=args.output.parent) as stage:
            target = Path(stage) / "hop.mp4"
            command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", "1280x720", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                       "-threads", "2", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                       "-movflags", "+faststart", str(target)]
            with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
                with encoder.stdin as pipe:
                    for tick, repeat, speed, title, detail in timeline:
                        pixels = frame_image(faces, film["text"], views, tick, speed, title, detail).tobytes()
                        for _ in range(repeat):
                            pipe.write(pixels)
            live.require(encoder.returncode == 0, "Video encoding failed")
            probe = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                     "stream=width,height,r_frame_rate,nb_frames", "-of", "json", str(target)]
            stream, = json.loads(subprocess.check_output(probe))["streams"]
            live.require((stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_frames"]))
                         == (*SIZE, f"{FPS}/1", count), "Encoded stream has the wrong dimensions or clock")
            args.output.hardlink_to(target)
    return dict(witness, frames=count, fps=FPS, duration_s=count/FPS, size=list(SIZE), sha256=live.digest(args.output),
                bytes=args.output.stat().st_size, format_helper=live.digest(template), film=live.digest(Path(__file__)),
                notebooks={r: v["grade"]["notebook"] for r, v in views.items()},
                first_receipts={r: v["grade"]["late_receipt"] for r, v in views.items()},
                best_rows={r: v["grade"]["confirmed_rows"] for r, v in views.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "evidence", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(render(cli.parse_args()), indent=2))
