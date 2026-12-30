"""Trace two steering decisions to the recorded screens, delivered holds and paired scores."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from os import link
from pathlib import Path
import re
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFilter


FPS, SIZE = 20, 1200
PLAYERS = {
    "parent": "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9",
    "candidate": "3679a4ad0b8e503ec41bc4566f884ffbd8d8438d818d3a5dc7ffd40a2d103529",
}
BOARD = (120, 0, 520, 400)
STAMP, CONTENT = (160, 100), (0, 20, 160, 100)
DETAIL = (30, 0, 130, 80)
INK, PAPER, DIM, LINE = "#0c1826", "#f5f7fa", "#bbcddd", "#2b4158"
BEFORE, AFTER, MARK = "#ffbe71", "#55dfbd", "#9bd4ff"
PANELS = ((48, "parent", "Revision 50", BEFORE), (616, "candidate", "Revision 52", AFTER))


def opening(folder, views):
    """Repeat the player's JPEG draft, crop and thresholds before any display scaling."""
    def sample(tick):
        key = views[tick - 1]
        path = folder / "pictures" / (key + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == key
        with Image.open(path) as source:
            assert source.size == (640, 400) and source.format == "JPEG"
            source.draft("L", STAMP)
            return source.convert("L").resize(STAMP, Image.Resampling.BOX).crop(CONTENT)

    title, field = sample(4), sample(12)
    histogram = title.histogram()
    gray = histogram.index(max(histogram))
    ink = title.point(lambda v: 255 if abs(v - gray) >= 48 else 0)
    density = ink.resize((1, ink.height), Image.Resampling.BOX).tobytes()
    bands = [m.span() for m in re.finditer(rb"[\x06-\xff]{3,}", density)]
    assert len(bands) >= 2 and bands[-1][0] - bands[0][1] >= 8

    def threshold(delta):
        return delta.point(lambda v: 255 if v >= 32 else 0)

    def edges(image):
        high = image.filter(ImageFilter.MaxFilter(3))
        low = image.filter(ImageFilter.MinFilter(3))
        return ImageChops.multiply(ink, threshold(ImageChops.difference(high, low)))

    change = threshold(ImageChops.difference(title, field))
    masks = dict(marked=ink, changed=ImageChops.multiply(ink, change),
                 background=ImageChops.subtract(change, ink), original=edges(title), remaining=edges(field))
    counts = {name: mask.histogram()[255] for name, mask in masks.items()}
    marked = counts["marked"]
    total = title.width * title.height
    assert 80 <= marked <= total // 3 and ink.crop(DETAIL).histogram()[255] == marked
    assert counts["changed"] * 4 < marked * 3 and counts["background"] * 4 >= total - marked
    assert counts["original"] * 2 >= marked and counts["remaining"] * 4 <= counts["original"]
    evidence = dict(jpegs={t: views[t - 1] for t in (4, 12)}, stamp=STAMP, content=CONTENT,
                    detail=DETAIL, background_gray=gray, mark_contrast=48, brightness_delta=32,
                    edge_window=3, edge_range=32, bands=bands, background_pixels=total - marked,
                    minimum_changed=(3 * marked + 3) // 4, minimum_background=(total - marked + 3) // 4,
                    minimum_original=(marked + 1) // 2, maximum_remaining=counts["original"] // 4,
                    counts=counts, mask_sha256={k: sha256(m.tobytes()).hexdigest() for k, m in masks.items()})
    return dict(title=title, field=field, **masks), evidence


def deliveries(folder, track, registry):
    """Read the accepted key intervals. Each camera picture precedes that tick's input."""
    presses = []
    for row in map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines()):
        tick, fields = row["frame"], row["fields"]
        assert all(fields["info"][k] == registry[k] for k in ("controls", "description"))
        if tick == 4:
            continue
        tool, params = track["replies"][tick - 4]
        receipt = fields["last_action"]
        assert receipt["ok"] and receipt["tool"] == tool and receipt["frame"] == tick
        if tool == "press_key":
            hold, = [part for part in fields["program"] if part["keys"]]
            duration = params.get("hold_ms", 100)
            assert params["key"] == "Space" and hold["start_frame"] == tick
            assert (hold["end_frame"] - tick) * 50 == duration
            presses.append(dict(request=tick - 4, down=tick, up=hold["end_frame"], ms=duration))
        else:
            assert tool == "skip"
    assert track["down"] == {t for press in presses for t in range(press["down"], press["up"])}
    assert presses[0] == dict(request=4, down=8, up=10, ms=100)
    return presses


def footage(benchmarks, study, root, style):
    reader = run_path(str(benchmarks / "round-entry/one-key/evidence.py"))["Recordings"](benchmarks)
    summary = style["read"](study / "summary.json")
    plan = style["pinned"](study / "registration.json", summary["registration"])
    lock = style["pinned"](study / "freeze.json", plan["freeze"])
    assert summary["freeze"] == plan["freeze"] and summary["players"] == plan["players"] == lock["players"] == PLAYERS
    assert lock["patch"] == style["digest"](Path(__file__).with_name("opening-timing.patch"))
    results = {}
    for name, row in summary["games"].items():
        results[name] = {}
        for role in PLAYERS:
            arm = row["live"][role]
            card = style["pinned"](study / "episodes" / name / (role + ".json"), arm["report"])
            assert card["notebook"] == PLAYERS[role] and card["registration"] == summary["registration"]
            assert card["replay"]["matching"] == 299 and card["seed"] == plan["games"][name]["seed"]
            score = card["recorded"]["scores"]["60"]["points"]
            assert score == arm["points"]["60"]
            results[name][role] = score
    assert list(results) == plan["names"] and len(results) == 8
    cameras = {}
    sources = dict(summary=style["digest"](study / "summary.json"), registration=summary["registration"],
                   freeze=plan["freeze"], patch=lock["patch"], results=results, outcomes=summary["outcomes"])
    for game in ("rolls", "parking"):
        cameras[game], sources[game] = load_pair(game, reader, study, root, style, plan, summary)
    samples, sources["opening"] = opening(root / "rolls/parent", cameras["rolls"]["parent"]["views"])
    return cameras, samples, sources


def load_pair(game, reader, study, root, style, plan, summary):
    case, pair = plan["games"][game], summary["games"][game]
    assert case["seed"] == pair["seed"] and case["seconds"] == pair["seconds"] == 60
    controls = case["registry"]["controls"]
    assert controls == case["usual_controls"].replace(" or retry after game over", "", 1) != case["usual_controls"]
    folder = study / "episodes" / game
    cameras, players = {}, {}
    for role, pin in PLAYERS.items():
        arm = pair["live"][role]
        report = style["pinned"](folder / (role + ".json"), arm["report"])
        card, replay = report["recorded"], report["replay"]
        assert report["game"] == game and report["role"] == role and report["registration"] == summary["registration"]
        assert report["seed"] == card["seed"] == case["seed"] and report["seconds"] == 60
        assert report["notebook"] == card["notebook"] == replay["notebook"] == pin
        assert card["ordered_requests"] == replay["ordered_requests"]
        assert card["steps"] == replay["matching"] == 299 and card["receipts"] == 298
        archive = folder / (role + ".tar.xz")
        assert report["archive"] == arm["archive"] and style["digest"](archive) == report["archive"]["sha256"]
        assert reader.restore(archive, [role], root / game) == report["archive"]["pictures"]
        camera = root / game / role
        track = style["camera"](camera, card)
        presses = deliveries(camera, track, case["registry"])
        scores = {}
        for cutoff in ("30", "60"):
            score = card["scores"][cutoff]
            tick, points = score["frame"], score["points"]
            assert points == arm["points"][cutoff] and 2 <= tick <= int(cutoff) * FPS - 4
            assert score["records"][-1] == dict(frame=tick, points=points, counter=score["source"])
            scores[cutoff] = dict(points=points, frame=tick, source=score["source"], jpegs=track["views"][tick-2:tick])
        assert scores["30"]["points"] <= scores["60"]["points"]
        final_press = int(track["replies"][1196][0] == "press_key")
        assert card["calls"]["press_key"] == len(presses) + final_press
        cameras[role] = dict(track, scores=scores, presses=presses)
        players[role] = dict(notebook=pin, report=arm["report"], archive=report["archive"]["sha256"],
                             matching=replay["matching"], presses=presses, scores=scores,
                             last_request_missing_receipt=bool(final_press))
    left, right = cameras.values()
    split = next(t for t in left["replies"] if left["replies"][t] != right["replies"][t])
    image = next(t for t, (a, b) in enumerate(zip(left["views"], right["views"], strict=True), 1) if a != b)
    assert split == pair["comparison"]["first_difference"] == 12
    assert image == pair["comparison"]["first_different_picture"] and image > 16
    assert left["replies"][8] == style["SKIP"]
    assert len(set(left["views"][:8])) == 1 and left["views"][3] != left["views"][11]
    if game == "rolls":
        assert " ".join(controls.split()) == "Space is the only button. Press Space to start. [Tap] Change angle [Hold] Fire"
        assert left["replies"][12] == style["SKIP"] and 16 not in left["down"]
        assert players["candidate"]["presses"][1] == dict(request=12, down=16, up=24, ms=400)
        assert len(players["parent"]["presses"]) == 1 and len(players["candidate"]["presses"]) == 32
        assert players["candidate"]["last_request_missing_receipt"]
        assert all(p["scores"]["60"]["points"] == 1 for p in players.values())
    else:
        assert " ".join(controls.split()) == "Space is the only button. Press Space to start. [Hold] Turn right"
        assert players["parent"]["presses"][1] == dict(request=12, down=16, up=24, ms=400)
        assert players["candidate"]["presses"][1] == dict(request=12, down=16, up=18, ms=100)
        assert [p["scores"]["30"]["points"] for p in players.values()] == [10, 2]
        assert [p["scores"]["60"]["points"] for p in players.values()] == [10, 22]
    return cameras, dict(seed=case["seed"], controls=controls, players=players, first_request=split, first_picture=image)


def storyboard(sources):
    evidence = sources["opening"]
    counts = evidence["counts"]
    fraction = counts["background"] / evidence["background_pixels"]
    scenes = []

    def pause(mode, seconds, title, line1, line2, pictures):
        scenes.append(dict(mode=mode, pictures=pictures, copies=round(seconds * FPS),
                           title=title, caption=[line1, line2]))

    pause("intro", 5.5, "The game started. SDCP thought it hadn’t.",
          "Both versions read “Press Space to start.”",
          "The instructions left out how to try again.", dict(parent=4, candidate=12))
    samples = dict(title=4, field=12)
    pause("brightness", 7, f"SDCP expected {evidence['minimum_changed']} pixels to change",
          "The gray field looked a lot like the old lettering.",
          "Most of those pixels barely changed brightness.", samples)
    pause("background", 6, "I added a second check",
          f"{fraction:.0%} of the background changed.",
          "Enough to look for the edges of the old letters.", samples)
    pause("edges", 7, f"Only {counts['remaining']} marks still have edges",
          "Almost every trace of the letters was gone.",
          "This time SDCP recognized the game had started.", samples)
    pause("pair", 5, "The first different decision",
          "A tap changes the angle. A hold fires.",
          "Revision 52 requests a 400 ms hold. Revision 50 skips.", dict(parent=12, candidate=12))
    scenes.append(dict(mode="pair", first=13, last=24, copies=8, title="The hold arrives at 0.80 s",
                       caption=["The request takes 200 ms to reach the game.",
                                "Each picture comes just before that frame’s input."]))
    scenes.append(dict(mode="pair", first=25, last=64, copies=4, title="The next two seconds",
                       caption=["Both recordings use the same starting conditions.",
                                "The key lights up while Space is down."]))
    def result(game, title, line1, line2):
        ticks = {role: p["scores"]["60"]["frame"] for role, p in sources[game]["players"].items()}
        pause("score", 7, title, line1, line2, ticks)

    result("rolls", "One minute. One point each.", "31 extra presses reached the game.",
           "Apparently it wanted better ones.")
    for scene in scenes:
        scene["game"] = "rolls"
    pause("pair", 5, "In PARKING, holding turns the car",
          "The old player steers for 400 ms.", "The new one tries a 100 ms tap.", dict(parent=12, candidate=12))
    scenes.append(dict(mode="pair", first=13, last=42, copies=4, title="Watch the first turn",
                       caption=["The two cars started in the same place.", "Only the timing changed."]))
    result("parking", "A late comeback", "Halfway through, the new player trailed 2 to 10.",
           "It reached 22 points with less than a second left.")
    for scene in scenes[-3:]:
        scene["game"] = "parking"
    outcomes = sources["outcomes"]
    pause("table", 9, "One minute each, eight games",
          f"Revision 52 won {outcomes['wins']}, tied {outcomes['ties']} and lost {outcomes['losses']}.",
          "Each pair used the same seed and instructions.", {})
    scenes[-1]["game"] = "practice"
    return scenes


def highlighted(picture, mask, color):
    tile = picture.point(lambda v: 15 + v * .28).convert("RGB")
    tile.paste(color, mask=mask)
    return tile


def analysis(view, mode, samples, evidence):
    counts = evidence["counts"]
    if mode == "background":
        tile = highlighted(samples["field"], samples["background"], MARK)
        view.text(120, 248, "Blue marks the changes below the score", 40, PAPER, True, 794)
        view.text(1080, 252, "0.60 s", 36, DIM, True, anchor="rt")
        view.canvas.paste(tile.resize((960, 480), Image.Resampling.NEAREST), (120, 315))
        label = f"{counts['background']:,} of {evidence['background_pixels']:,} background pixels changed"
        view.text(600, 857, label, 49, MARK, True, 1104, "mt")
        return
    if mode == "brightness":
        panels = (("marked", MARK, "marked pixels", "Title and controls"),
                  ("changed", BEFORE, "changed", "Same positions in play"))
    else:
        panels = (("original", MARK, "with edges", f"Minimum to test   {evidence['minimum_original']}"),
                  ("remaining", AFTER, "with edges", f"Maximum to pass   {evidence['maximum_remaining']}"))
    for x, tick, key, panel in zip((48, 616), (4, 12), ("title", "field"), panels, strict=True):
        mask, color, label, note = panel
        view.text(x, 247, "Before start" if tick == 4 else "After start", 41, PAPER, True)
        view.text(x + 536, 251, f"{tick / FPS:.2f} s", 36, DIM, True, anchor="rt")
        tile = highlighted(samples[key], samples[mask], color).crop(DETAIL)
        view.canvas.paste(tile.resize((536, 429), Image.Resampling.NEAREST), (x, 315))
        view.text(x + 268, 803, f"{counts[mask]} {label}", 56, color, True, 536, "mt")
        view.text(x + 268, 886, note, 38, DIM, False, 536, "mt")


def pair(view, scene, frame):
    mode = scene["mode"]
    for x, role, title, color in PANELS:
        track = view.cameras[scene["game"]][role]
        tick = scene["pictures"][role] if frame is None else frame
        if mode == "intro":
            title = "Title screen" if role == "parent" else "Playfield"
            color = PAPER
        view.text(x, 247, title, 43, color, True)
        if mode != "pair":
            view.text(x + 536, 252, f"{tick / FPS:.2f} s", 36, DIM, True, anchor="rt")
        board = view.frame(scene["game"], role, tick).crop(BOARD)
        view.canvas.paste(board.resize((536, 536), Image.Resampling.NEAREST), (x, 310))
        if mode == "intro":
            continue
        view.draw.rectangle((x, 846, x + 535, 852), color)
        if mode == "score":
            score = track["scores"]["60"]["points"]
            unit = "point" if score == 1 else "points"
            view.text(x, 887, f"{score:,} {unit}", 57, color, True, 284)
            halfway = track["scores"]["30"]["points"]
            view.text(x + 536, 900, f"{halfway:,} at 30 s", 37, DIM, True, 232, "rt")
            continue
        down = tick in track["down"]
        view.draw.rounded_rectangle((x, 879, x + 245, 955), 12, fill=color if down else LINE)
        view.text(x + 123, 901, "Space down" if down else "Space up", 35, INK if down else PAPER, True, 225, "mt")
        if down:
            press = next(p for p in track["presses"] if p["down"] <= tick < p["up"])
            reply = f"{(press['up'] - tick) * 50} ms left"
        else:
            tool, params = track["replies"][tick - tick % 4]
            reply = f"Ask for {params.get('hold_ms', 100)} ms" if tool == "press_key" else "Skip"
        view.text(x + 536, 901, reply, 36, color, True, 275, "rt")
    if mode == "intro":
        view.text(600, 895, "Both tapped Space at 0.40 s.", 44, MARK, True, 1104, "mt")


def paint(view, scene, tick, samples, evidence):
    view.canvas = Image.new("RGB", (SIZE, SIZE), INK)
    view.draw = ImageDraw.Draw(view.canvas)
    mode = scene["mode"]
    view.text(48, 45, "SDCP    /    " + scene["game"].upper(), 32, AFTER, True)
    label = "LOCAL PRACTICE"
    if mode == "pair":
        label = "PAUSED" if tick is None else f"{scene['copies']}× SLOWER"
        clock = scene["pictures"]["parent"] if tick is None else tick
        view.text(600, 44, f"{clock / FPS:.2f} s", 34, PAPER, True, anchor="mt")
    elif mode in ("brightness", "background", "edges"):
        label = "160 × 100 GRAYSCALE"
    view.text(1152, 45, label, 32, DIM, True, anchor="rt")
    view.text(48, 118, scene["title"], 69, PAPER, True, 1104)
    if mode == "table":
        view.text(48, 245, "Best score", 36, DIM, True)
        for x, role, title, color in PANELS:
            view.text(736 if role == "parent" else 1146, 245, title, 36, color, True, anchor="rt")
        for i, (name, scores) in enumerate(view.summary["results"].items()):
            y = 330 + 82 * i
            view.draw.line((48, y - 21, 1152, y - 21), LINE, 2)
            view.text(48, y, name.upper(), 42, PAPER, True)
            for x, role, color in ((736, "parent", BEFORE), (1146, "candidate", AFTER)):
                leading = scores[role] > min(scores.values())
                view.text(x, y, str(scores[role]), 43, color if leading else DIM, leading, anchor="rt")
    elif mode in ("intro", "pair", "score"):
        pair(view, scene, tick)
    else:
        analysis(view, mode, samples, evidence)
    view.draw.line((48, 990, 1152, 990), LINE, 3)
    view.text(600, 1036, scene["caption"][0], 44, PAPER, True, 1104, "mt")
    view.text(600, 1105, scene["caption"][1], 42, DIM, False, 1104, "mt")
    return view.canvas


def encode(view, scenes, samples, evidence, encoded):
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE}x{SIZE}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(encoded)]
    frames = 0
    with Popen(command, stdin=PIPE) as encoder:
        with encoder.stdin:
            for scene in scenes:
                scene["starts_at_s"] = frames / FPS
                timeline = (None,) if "pictures" in scene else range(scene["first"], scene["last"] + 1)
                for tick in timeline:
                    pixels = paint(view, scene, tick, samples, evidence).tobytes()
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    return frames


def render(benchmarks, study, output, root):
    style = run_path(str(benchmarks / "round-entry/still-questions/film.py"))
    cameras, samples, sources = footage(benchmarks, study, root, style)
    view = style["Renderer"](benchmarks.parent / "site/fonts", root, cameras, sources)
    scenes = storyboard(sources)
    encoded = root / "film.mp4"
    frames = encode(view, scenes, samples, sources["opening"], encoded)
    link(encoded, output)
    return dict(video=style["digest"](output), sources=sources, fps=FPS, frames=frames,
                seconds=frames / FPS, scenes=scenes, board_crop=BOARD,
                original_jpegs={g: {r: sorted(keys) for r, keys in row.items()} for g, row in view.used.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "study", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(args.output)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        print(json.dumps(render(args.benchmarks, args.study, args.output, Path(temp)), indent=2, allow_nan=False))
