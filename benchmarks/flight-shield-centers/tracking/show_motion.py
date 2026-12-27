"""Annotate received game pictures and show the two first Ubuntu practice pairs."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from tracking import BENCH, HERE, follow, load_agent, load_original, read, verify_kit
from games import recording
from verify_pairs import unpack

FONTS = BENCH.parent / "site/fonts"

NIGHT, PANEL, GRID = "#0e151e", "#172431", "#374553"
WHITE, GRAY, MINT, GOLD = "#faf7ef", "#bdc9d4", "#70f5cc", "#ffb665"
SIDES = (("selected", "Original", GOLD), ("trial", "New aim", MINT))
EXAMPLES = {"g": 1360, "h": 248}


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf"), size)


def text(draw, x, y, value, size, color, bold=False, anchor="lm"):
    face = font(size, bold)
    left, top, right, bottom = draw.textbbox((x, y), value, font=face, anchor=anchor)
    if left < 0 or right > 1440 or top < 0 or bottom > 810:
        raise ValueError(f"Caption outside the image: {value}")
    draw.text((x, y), value, fill=color, font=face, anchor=anchor)


def page(heading, subhead, stamp):
    image = Image.new("RGB", (1440, 810), NIGHT)
    d = ImageDraw.Draw(image)
    text(d, 50, 44, "SDCP     /     ASTEROID CAPITALIST", 22, MINT, True)
    text(d, 1390, 44, stamp, 22, GRAY, True, "rm")
    d.line((50, 76, 1390, 76), fill=GRID, width=2)
    text(d, 48, 131, heading, 54, WHITE, True)
    text(d, 50, 193, subhead, 30, GRAY)
    return image, d


def marker(d, x, y, color, radius=20):
    for outline, width in ((NIGHT, 8), (color, 4)):
        d.ellipse((x-radius, y-radius, x+radius, y+radius), outline=outline, width=width)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        start = x + dx * (radius - 7), y + dy * (radius - 7)
        end = x + dx * (radius + 9), y + dy * (radius + 9)
        d.line((start, end), fill=color, width=3)


def overview(shots, sample, tick):
    image, d = page("Where will this ship be in 0.58 seconds?",
                    "I gave two versions of SDCP the same view.", "COURSE G     /     GAME CAMERA")
    with Image.open(BytesIO(shots["g"][tick][1])) as im:
        image.paste(im.crop((0, 105, 1600, 741)).resize((1340, 533), Image.Resampling.LANCZOS), (50, 237))
    if tick == sample["frame"]:
        x, y = sample["centers"][0]
        x, y = 50 + round(x * 1340 / 1600), 237 + round((y-105) * 533 / 636)
        d.ellipse((x-47, y-47, x+47, y+47), outline=WHITE, width=4)
        d.line((x-47, y, x-120, y), fill=WHITE, width=3)
        text(d, x-136, y, "Track this one", 27, WHITE, True, "rm")
    return image


def grid_view(inputs, show_new):
    heading = "The ship flew left. I measured a dive."
    subhead = "One pixel in SDCP’s small picture covers eight pixels in the game."
    if show_new:
        heading = "I used the brightness of 15 pixels."
        subhead = "The white cockpit sits between two red wings. Its center can fall between pixels."
    image, d = page(heading, subhead, "COURSE G     /     0.10 SECONDS APART")
    for index, (im, coarse, precise) in enumerate(inputs):
        left = 50 + index * 454
        top = 291
        text(d, left, 260, ("First picture", "Second picture")[index], 26, WHITE, True)
        cell = 38
        thumb = im.crop((96, 34, 107, 44)).resize((11*cell, 10*cell), Image.Resampling.NEAREST)
        image.paste(thumb, (left, top))
        for n in range(1, 11):
            d.line((left+n*cell, top, left+n*cell, top+10*cell), fill=GRID)
        for n in range(1, 10):
            d.line((left, top+n*cell, left+11*cell, top+n*cell), fill=GRID)
        x, y = (precise if show_new else coarse)
        color = MINT if show_new else GOLD
        if show_new:
            a = left + (coarse[0]//8 - 96 - 2)*cell
            b = top + (coarse[1]//8 - 34 - 1)*cell
            d.rectangle((a, b, a + 5*cell, b + 3*cell), outline=MINT, width=3)
        marker(d, left + (x/8-96)*cell, top + (y/8-34)*cell, color, 13)
    y1, y2 = inputs[0][1][1], inputs[1][1][1]
    dy = inputs[1][2][1] - inputs[0][2][1]
    text(d, 986, 301, "Vertical movement", 31, WHITE, True)
    text(d, 986, 392, "Original", 27, GOLD, True)
    text(d, 984, 452, f"{y2-y1:.0f} px down", 53, WHITE, True)
    if show_new:
        text(d, 986, 557, "New aim", 27, MINT, True)
        text(d, 984, 617, f"{-dy:.2f} px up", 53, WHITE, True)
    text(d, 50, 731, "The game sends 20 pictures a second. I used two I already had.", 29, GRAY)
    return image


def flight(shots, case, sample, offset):
    start = sample["frame"]
    if case == "g":
        box = (545, 180, 965, 435)
        heading = "Watch the white cockpit."
        lead = "Both rings stay where SDCP predicted the cockpit would be."
    else:
        box = (470, 138, 890, 393)
        heading = "This one changed direction."
        lead = "I expected the ship to keep climbing. It started to level out."
    image, d = page(heading, lead, f"COURSE {case.upper()}     /     4× SLOWER")
    with Image.open(BytesIO(shots[case][start + offset][1])) as im:
        image.paste(im.crop(box).resize((840, 510), Image.Resampling.LANCZOS), (50, 244))

    def point(xy):
        return 50 + (xy[0]-box[0])*2, 244 + (xy[1]-box[1])*2

    for pos in sample["centers"][:offset]:
        x, y = point(pos)
        d.ellipse((x-4, y-4, x+4, y+4), fill=WHITE)
    x, y = point(sample["centers"][offset])
    d.ellipse((x-75, y-75, x+75, y+75), outline=WHITE, width=2)
    for i, (key, label, color) in enumerate(SIDES):
        marker(d, *point(sample[key]), color)
        marker(d, 981, 468+i*98, color)
        text(d, 1032, 468+i*98, label, 36, color, True)
    text(d, 950, 296, "Time since prediction", 27, GRAY)
    text(d, 946, 363, f"{offset * .05:.2f} s", 58, WHITE, True)
    text(d, 950, 681, "White dots trace the", 27, GRAY)
    text(d, 950, 718, "recorded path.", 27, GRAY)
    return image


def arrival(shots, case, sample):
    title = "Less than a pixel off." if case == "g" else "This time the original was closer."
    image, d = page(title, "I estimated its position at 0.58 s from the pictures just before and after.",
                    f"COURSE {case.upper()}     /     DISTANCE FROM THE COCKPIT")
    cx, cy = map(round, sample["future"])
    for i, step in enumerate((11, 12)):
        left = 50 + 449*i
        top = 298
        box = (cx-103, cy-103, cx+103, cy+103)
        with Image.open(BytesIO(shots[case][sample["frame"]+step][1])) as im:
            image.paste(im.crop(box).resize((412, 412), Image.Resampling.LANCZOS), (left, top))
        text(d, left, 266, f"{step/20:.2f} s", 27, WHITE, True)
        for key, _, color in SIDES:
            x, y = sample[key]
            marker(d, left+2*(x-box[0]), top+2*(y-box[1]), color)
        x, y = sample["centers"][step]
        x, y = left+2*(x-box[0]), top+2*(y-box[1])
        d.ellipse((x-5, y-5, x+5, y+5), outline=NIGHT, width=2, fill=WHITE)
    for i, (key, label, color) in enumerate(SIDES):
        top = 343+i*196
        marker(d, 995, top, color)
        text(d, 1040, top, label, 31, color, True)
        text(d, 970, top+82, f"{sample[key + '_error']:.1f} px", 66, WHITE, True)
    return image


def counts(stats):
    eligible = sum(row["all_leads"]["readable"] for row in stats.values())
    heading = "How often was I within 15 pixels?"
    paths = sum(r["controls"] - r["exclusions"]["without_four_positions"] for r in stats.values())
    sub = f"I could follow the same cockpit through {eligible} of {paths} paths across two recordings."
    image, d = page(heading, sub, "COURSES G + H     /     FIRST POINTER POSITION")
    for i, (key, label, color) in enumerate(SIDES):
        y = 314 + i*164
        count = sum(s["all_leads"][key]["within_15"] for s in stats.values())
        text(d, 50, y, label, 32, color, True)
        text(d, 1390, y, f"{count} of {eligible}", 40, WHITE, True, "rm")
        d.rectangle((50, y+41, 1390, y+96), fill=PANEL)
        d.rectangle((50, y+41, 50 + round(1340*count/eligible), y+96), fill=color)
    text(d, 50, 681, "That measures aim. I still had to play the game.", 38, WHITE, True)
    return image


def examples(cache, kit, trial):
    verify_kit(kit)
    sys.path[:0] = [str(trial), str(kit)]
    module = load_agent(trial, read(HERE / "package.json"), "flight_trial")
    shots, stats, samples = {}, {}, {}
    for case, frame in EXAMPLES.items():
        stats[case] = read(HERE / f"{case}.json")
        tracks = (HERE / f"{case}-tracks.jsonl").read_bytes()
        assert sha256(tracks).hexdigest() == stats[case]["samples_sha256"]
        sample, = (r for r in map(json.loads, tracks.splitlines()) if r["frame"] == frame)
        _, photos = load_original(cache, case)
        assert sample["lead"] == .58 and sha256(photos[frame]).hexdigest() == sample["picture"]
        (future, path), reason = follow(photos, frame, sample["origin"], sample["lead"])
        assert not reason and dist(future, sample["future"]) < .01
        assert sample["centers"] == [list(p) for p in path]
        for key, _, _ in SIDES:
            assert abs(dist(future, sample[key]) - sample[key + "_error"]) < .001
        samples[case] = sample
        times = {frame+i for i in range(13)}
        if case == "g":
            times.update(range(frame-40, frame, 2))
            previous, now = [module.game_frame(photos[t])[0] for t in (frame-2, frame)]
            current = sample["origin"]
            prior = module.previous_sprite(photos[frame-2], current, (1600, 1000), image=previous)
            inputs = [(im, p, module.cockpit_center(im, (int(p[0]/8), int(p[1]/8))))
                      for im, p in ((previous, prior), (now, current))]
            for slot, key in ((1, "selected"), (2, "trial")):
                old, new = inputs[0][slot], inputs[1][slot]
                assert [round(y + 5.8*(y-x)) for x, y in zip(old, new)] == sample[key]
        shots[case] = {t: ({"image_sha256": sha256(photos[t]).hexdigest()}, photos[t]) for t in sorted(times)}
    return shots, dict(inputs=inputs, samples=samples, stats=stats)


def scenes(shots, report):
    samples = report["samples"]
    start = samples["g"]["frame"]
    for tick in range(start-40, start+1, 2):
        yield overview(shots, samples["g"], tick), (18 if tick == start else 1)
    for detail in (False, True):
        yield grid_view(report["inputs"], detail), 37
    for case, sample in samples.items():
        for offset in range(13):
            yield flight(shots, case, sample, offset), (11 if offset == 0 else 2)
        yield arrival(shots, case, sample), 32
    yield counts(report["stats"]), 42
    for pair in report["pairs"].values():
        for offset in range(-40, 1, 2):
            yield games(shots, pair, offset), (21 if offset == 0 else 1)
    yield finish(report["combined"]), 44


def evidence(shots, pairs, cache):
    from practice_hud import pictured_panel, read_flight_menu, read_panel
    for case, pair in pairs.items():
        with recording(case, cache) as archive:
            records = unpack(archive, case)
        assert pair["comparable"]
        fork = pair["first_changed_request"]
        for role, (data, photos) in records.items():
            score = pair[role]
            rows = list(map(json.loads, data["turns.jsonl"].splitlines()))
            assert rows[fork//4-1]["params"] == pair["first_commands"][role]["params"]
            by_tick = {round(t*20): key for p in json.loads(data["pictures.json"]) for t, key in p["recent"]}
            # Freeze at the last picture showing this verified amount.
            best = score["best_cash"]
            last = next(row for row in reversed(rows) if best in (row.get("cash"), row.get("result_cash")))
            top = last["frame"]
            hud = read_panel(pictured_panel(photos[by_tick[top]])) or read_flight_menu(photos[by_tick[top]])
            assert best in (hud.get("cash"), hud.get("result_cash"))
            frames = {t: ({"image_sha256": by_tick[t]}, photos[by_tick[t]]) for t in range(top-40, top+1, 2)}
            shots[f"{case}-{role}"] = frames


def games(shots, pair, offset):
    case = pair["case"]
    outcome = offset == 0
    image, d = page("What did that earn?",
                    "Each camera stops at the best cash I could verify in 85 seconds of play.",
                    f"FRESH COURSE {case.upper()}     /     PRACTICE")
    for i, (role, label, color) in enumerate(SIDES):
        frames = shots[f"{case}-{role}"]
        t = max(frames) + offset
        x = 50 + i*680
        text(d, x, 265, label, 30, color, True)
        text(d, x+660, 265, f"{t/20:.2f} s", 27, GRAY, False, "rm")
        with Image.open(BytesIO(frames[t][1])) as im:
            image.paste(im.crop((0, 0, 1600, 900)).resize((660, 371), Image.Resampling.LANCZOS), (x, 299))
        if outcome:
            score = pair[role]
            text(d, x, 729, f"${score['best_cash']:,}", 52, color, True)
            text(d, x+660, 730, f"{score['reserve_losses']} ships lost in 85 s", 27, WHITE, False, "rm")
    return image


def finish(result):
    old, new = result["selected"], result["trial"]
    difference = new["best_cash"] - old["best_cash"]
    title = (f"I earned ${abs(difference):,} {'more' if difference > 0 else 'less'}."
             if difference else "All that for a tie.")
    image, d = page(title, "I added the best verified cash from each course and counted every ship lost.",
                    "TWO COURSES     /     PRACTICE TOTALS")
    text(d, 603, 325, "Best cash", 31, GRAY, True)
    text(d, 1350, 325, "Ships lost", 31, GRAY, True, "rm")
    for i, (role, label, color) in enumerate(SIDES):
        y = 421+135*i
        d.line((50, y-62, 1390, y-62), fill=GRID, width=2)
        text(d, 64, y, label, 44, color, True)
        text(d, 600, y, f"${result[role]['best_cash']:,}", 59, WHITE, True)
        text(d, 1350, y, str(result[role]["reserve_losses"]), 59, WHITE, True, "rm")
    decision = ("The new aim earned a wider test." if result["passed"] else "I kept the original player.")
    text(d, 50, 682, decision, 39, WHITE, True)
    text(d, 50, 746, "I required at least 5% more cash without losing more ships.", 29, GRAY)
    return image


def render(shots, report, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1440x810",
            "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination)]
    count = 0
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for image, duration in scenes(shots, report):
            pixels = image.tobytes()
            for _ in range(duration):
                encoder.stdin.write(pixels)
            count += duration
    if encoder.returncode:
        raise RuntimeError("Failed to encode the comparison")
    return dict(seconds=count / 10, sha256=sha256(destination.read_bytes()).hexdigest(),
                cameras={host: {str(f): r["image_sha256"] for f, (r, _) in pics.items()}
                         for host, pics in shots.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("earlier", "kit", "trial", "destination"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--cache", type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Use Python with assertions enabled")
    shots, report = examples(args.earlier, args.kit, args.trial)
    report.update(read(HERE / "results.json"))
    evidence(shots, report["pairs"], args.cache)
    print(json.dumps(render(shots, report, args.destination), indent=2))
