"""Show the first different move at quarter speed and both complete pairs at 15×."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from make import HERE, PREVIOUS

sys.path.insert(0, str(PREVIOUS))
from film import GOLD, MINT, SOFT, WHITE, clock, contents, crop, history, label, page, read
from check_games import board, separated

PAIR = ("descent", "combined")


def cameras(case, results):
    sources = {}
    for role in PAIR:
        path = HERE / f"{case}-{role}.tar.xz"
        game = results["games"][case][role]
        assert sha256(path.read_bytes()).hexdigest() == game["archive_sha256"]
        files = contents(path)
        clears = sorted(e["frame"] for e in game["clears"] if e["verified"] for _ in e["rows"])
        sources[role] = files, history(files), clears
    return sources


def detail(boards, case, where):
    start = where["frame"]
    end = max(where["control_full"], where["trial_full"])
    for tick in range(start, end + 1):
        elapsed = (tick - start) * 50
        image, d = page("How soon can I see all four squares?", f"Board {case.upper()}    /    0.25×",
                        f"{clock(tick)}    /    +{elapsed} ms")
        for x, role, name, color, ready in (
            (60, "descent", "Wait for gravity", GOLD, where["control_full"]),
            (664, "combined", "Tap Down once", MINT, where["trial_full"]),
        ):
            files, timeline, _ = boards[role]
            label(d, x, 232, name, 37, color, True)
            view = crop(files, timeline[tick]).crop((2, 2, 322, 194))
            image.paste(view.resize((556, 334)), (x, 287))
            if tick < ready:
                label(d, x, 691, "Partly visible", 34, SOFT)
            else:
                label(d, x, 691, f"Full view in {(ready-start)*50} ms", 34, color, True)
        d.line((60, 769, 1220, 769), "#394044", 2)
        if tick == start:
            note = "Same picture. The rest of the piece is above the board."
        elif tick == end:
            lead = where["saved_s"]
            note = f"The tap got the full shape {lead:.2f} seconds sooner." if lead > 0 else "Both first views are on the clock."
        else:
            note = "The camera records a picture every 50 ms."
        label(d, 60, 848, note, 34, WHITE, True)
        yield image, 29 if tick in (start, end) else 2


def races(sources):
    for tick in [*range(1, 3596, 30), 3596]:
        image, d = page("Does the extra time buy another row?", "Two fresh boards    /    15×",
                        clock(tick))
        for offset, case in ((60, "c"), (666, "d")):
            label(d, offset, 222, "Board " + case.upper(), 30, WHITE, True)
            for idx, (role, name, color) in enumerate(zip(PAIR, ("Wait", "Tap"), (GOLD, MINT))):
                left = offset + idx * 286
                files, timeline, clears = sources[case][role]
                label(d, left, 288, name, 29, color, True)
                label(d, left + 263, 288, "1 row" if bisect_right(clears, tick) == 1 else f"{bisect_right(clears, tick)} rows", 26, color, True, "rm")
                image.paste(crop(files, timeline[tick]).resize((264, 524)), (left, 337))
        d.rectangle((60, 913, 1220, 921), "#394044")
        d.rectangle((60, 913, 60 + 1160 * tick / 3596, 921), MINT)
        yield image, 22 if tick == 3596 else 1


def finish(sources, results):
    image, d = page("Where did the extra piece go?", "Board C    /    Last picture",
                    "White rings mark covered holes")
    for left, role, name, color in ((60, "descent", "Wait", GOLD), (670, "combined", "Tap", MINT)):
        files, timeline, _ = sources[role]
        game = results["games"]["c"][role]
        ending = game["ending_pile"]
        last = ending["final_picture"]
        assert last == timeline[max(timeline)]
        pile = separated(board(files["pictures/" + ending["entry_picture"] + ".jpg"], (848, 720))[0])
        holes = [(r, c) for r in range(20) for c in range(10)
                 if (r, c) not in pile and any((i, c) in pile for i in range(r))]
        assert len(holes) == ending["covered_holes"] and min(r for r, c in pile) >= 8
        count = f"{len(holes)} hole" if len(holes) == 1 else f"{len(holes)} holes"
        label(d, left, 225, f"{name}     /     {ending['pieces_placed']} pieces, {count}", 32, color, True)
        lower = crop(files, last).crop((2, 258, 322, 642))
        image.paste(lower.resize((530, 636)), (left, 272))
        for r, c in holes:
            x = left + c * 53 + 26
            y = 272 + (r - 8) * 53 + 26
            d.ellipse((x - 13, y - 13, x + 13, y + 13), outline=WHITE, width=4)
    yield image, 55


def scorecard(results):
    image, d = page("Rows cleared in three minutes", "External practice", "Eight complete games")
    for x, caption in ((745, "Board C"), (956, "Board D"), (1190, "Total")):
        label(d, x, 232, caption, 30, SOFT, True, "rm")
    for row, (role, name) in enumerate((("selected", "Selected player"), ("reveal", "Add the early tap"),
                                        ("descent", "Paired drops"), ("combined", "Paired drops + early tap"))):
        y = 326 + 110 * row
        color = (GOLD, MINT)[row % 2]
        label(d, 60, y, name, 36, color, True)
        for x, case in ((745, "c"), (956, "d")):
            label(d, x, y, str(results["games"][case][role]["rows"]), 42, WHITE, True, "rm")
        label(d, 1190, y, str(results["rows"][role]), 48, color, True, "rm")
    d.line((60, 738, 1220, 738), "#394044", 2)
    change = results["rows"]["combined"] - results["rows"]["selected"]
    paired = results["rows"]["combined"] - results["rows"]["descent"]
    label(d, 60, 813, f"Combined     /     {change:+d} vs. selected     /     {paired:+d} vs. paired drops", 39, WHITE, True)
    label(d, 60, 900, "Camera evidence    /    github.com/lucronn/sdcp/issues/333", 25, SOFT)
    yield image, 59


def scenes(results):
    assert results["checks"]["all_games"] and results["checks"]["first_taps"]
    sources = {case: cameras(case, results) for case in ("c", "d")}
    first = results["first_reveal"]
    case = max(sources, key=lambda name: first[name]["paired"]["saved_s"])
    yield from detail(sources[case], case, first[case]["paired"])
    yield from races(sources)
    yield from finish(sources["c"], results)
    yield from scorecard(results)


def render(path):
    results = read(HERE / "results.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x960",
               "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
               "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for image, duration in scenes(results):
            raw = image.tobytes()
            for _ in range(duration):
                encoder.stdin.write(raw)
            count += duration
    if encoder.returncode:
        raise RuntimeError("Failed to encode the comparison")
    print(count, count / 10, sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    render(parser.parse_args().path)
