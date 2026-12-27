"""Use a matched camera pair to show one loop, the two landings and the four-minute scores."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "repeated-walk"
sys.path.insert(0, str(PREVIOUS))
art = run_path(str(PREVIOUS / "film.py"))
font, crop, frames, ledger = (art[k] for k in ("font", "crop", "frames", "ledger"))
PAPER, INK, DIM = "#f6f4ed", "#102535", "#485f6c"
GREEN, MINT, ORANGE = "#006653", "#78ffd3", "#ffbf77"
SIDES = [("parent", "Current player", ORANGE), ("trial", "New player", MINT)]
FPS = 10


def text(d, x, y, value, size, color=INK, bold=False, anchor="lm", width=1346):
    face = font(size, bold)
    left, _, right, _ = d.textbbox((x, y), value, font=face, anchor=anchor)
    if left < 0 or right > 1440 or right - left > width:
        raise ValueError(f"Label exceeds its space: {value}")
    d.text((x, y), value, fill=color, font=face, anchor=anchor)


def canvas(title, lead, stamp):
    image = Image.new("RGB", (1440, 810), PAPER)
    draw = ImageDraw.Draw(image)
    text(draw, 48, 43, "SDCP     /     BLARGLIKE", 24, GREEN, True)
    text(draw, 1392, 43, stamp, 23, DIM, True, "rm")
    draw.line((48, 76, 1392, 76), fill="#c5cbc8", width=2)
    text(draw, 46, 126, title, 53, INK, True)
    text(draw, 48, 186, lead, 29, DIM)
    return image, draw


def pane(image, d, slot, data, focus, end, *, sides=SIDES, action_label=None):
    _, name, color = sides[slot]
    row, jpeg = data
    pos = row["maze_tiles"].index("@")
    hud = row["hud"]
    x = 48 + slot * 684
    done = row["frame"] == end
    key = row["params"].get("key", "")
    arrow = key if key and not done else None
    view = crop(jpeg, pos if done else focus, pos, color, arrow)
    view = view.resize((660, 396), Image.Resampling.LANCZOS)
    d.rectangle((x, 232, x + 659, 762), fill=INK)
    text(d, x + 22, 266, name, 29, color, True)
    label = f"Floor {hud['floor']}  /  {row['seconds']:.1f} s"
    text(d, x + 638, 266, label, 26, PAPER, False, "rm")
    image.paste(view, (x, 300))
    label = "Arrived" if done else (action_label or key.removeprefix("Arrow") or "Wait")
    text(d, x + 22, 728, label, 27, color, True)
    unit = "nutrient" if hud["nutrients"] == 1 else "nutrients"
    text(d, x + 638, 728, f"{hud['battery']} charge   /   {hud['nutrients']} {unit}",
         26, PAPER, False, "rm")


def overview_heading(peaks, sides, host, freeze):
    before, after = [peaks[role] for role, _, _ in sides]
    title = "The next two minutes in six seconds."
    lead = "Each camera stops at its highest score. Watch the circles."
    stamp = "20× SPEED"
    if freeze:
        title = f"{after['score'] - before['score']:+,} points on this board."
        lead = (f"The game multiplies floor by nutrients. {before['floor']} × {before['nutrients']} became "
                f"{after['floor']} × {after['nutrients']}.")
        stamp = "BEST SCORES"
    return title, lead, f"NOVEMBER 13     /     {host}     /     {stamp}"


def overview(samples, tick, peaks, host, *, freeze=False, sides=SIDES, heading=None):
    image, draw = canvas(*(heading or overview_heading(peaks, sides, host, freeze)))
    for i, (role, name, color) in enumerate(sides):
        row, jpeg = samples[role][min(tick, peaks[role]["frame"])]
        hud = row["hud"]
        x = 48 + i * 684
        draw.rectangle((x, 232, x + 659, 762), fill=INK)
        text(draw, x + 22, 266, name, 29, color, True)
        text(draw, x + 638, 266, f"{row['seconds']:.1f} s    /    {hud['score']:,} pts", 28, PAPER, True, "rm")
        with Image.open(BytesIO(jpeg)) as frame:
            assert frame.size == (1600, 1000)
            board = frame.crop((118, 45, 1482, 955)).resize((594, 396), Image.Resampling.LANCZOS)
            image.paste(board, (x + 33, 300))
            if freeze:
                # Magnify the original nutrient, floor and score counters together.
                left = 255 if hud["battery"] < 10 else 265
                strip = frame.crop((left, 0, left + 404, 38)).resize((638, 60), Image.Resampling.LANCZOS)
                draw.rectangle((x, 699, x + 659, 758), fill="black")
                image.paste(strip, (x + 11, 699))
            else:
                text(draw, x + 22, 728, f"Floor {hud['floor']}", 27, color, True)
                text(draw, x + 638, 728, f"{hud['nutrients']} nutrients", 26, PAPER, False, "rm")
        cells = row["maze_tiles"]
        if cells and cells.count("@") == 1:
            y, col = divmod(cells.index("@"), 30)
            cx, cy = round(x + 33 + (col + 0.5) * 19.8), round(300 + (y + 0.5) * 19.8)
            draw.ellipse((cx - 19, cy - 19, cx + 19, cy + 19), outline=INK, width=6)
            draw.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), outline=color, width=4)
    return image


def scores(outcomes):
    pairs = outcomes["boards"]
    title = "Four boards. One win, two ties and a loss."
    ubuntu = [pairs[f"ubuntu-nov{day}"]["delta"] for day in (13, 18, 25, 26)]
    assert ubuntu == [127, 0, 0, -31] and not outcomes["gameplay_passed"]
    image, draw = canvas(title, "Best scores in four minutes. I ran the first board twice, once on each system.",
                         "CONTEST PRACTICE     /     FULL GAMES")
    draw.rectangle((48, 232, 1391, 685), fill=INK)
    columns = (94, 862, 1100, 1346)
    for i, name in enumerate(("Practice board", "Current", "New", "Change")):
        text(draw, columns[i], 282, name, 28, (PAPER, ORANGE, MINT, PAPER)[i], True, "rm" if i else "lm")
    draw.line((94, 318, 1346, 318), fill=DIM, width=2)
    for n, (name, report) in enumerate(pairs.items()):
        host, date = name.split("-")
        if not report["passed"]:
            raise ValueError(f"Review the incomplete clock for {name}")
        before, after = report["peak_full"]
        y = 359 + 68 * n
        title = f"Nov {date[3:]}    /    " + ("Mac" if host == "mac" else "Ubuntu")
        text(draw, columns[0], y, title, 30, PAPER)
        values = (f"{before:,}", f"{after:,}", f"{after-before:+,}" if after != before else "Tie")
        color = MINT if after > before else ORANGE if after < before else PAPER
        for x, value, shade in zip(columns[1:], values, (PAPER, PAPER, color)):
            text(draw, x, y, value, 34, shade, True, "rm")
    text(draw, 48, 740, "The new boards were a tie and a 31-point loss. I kept the current player.", 29, DIM)
    return image


def movie(pair, label, destination):
    summary = json.loads((HERE / f"{label}.json").read_bytes())
    results = json.loads((HERE / "results.json").read_bytes())
    fork = summary["first_diversion"]
    assert fork and fork["confirmed"] and summary["eligible"]
    split = fork["frame"]
    center = fork["position"]
    ready = {r: round(fork[r]["exit_seconds"] * 20) for r, _, _ in SIDES}
    assert min(ready.values()) > split and max(ready.values()) - split <= 120
    assert summary["matching_picture_prefix"] >= split // 4
    peaks = {r: summary["players"][r]["pictured_peak"] for r, _, _ in SIDES}
    finish = max(p["frame"] for p in peaks.values())
    fast = range(max(ready.values()), finish, 40)
    samples = {}
    for role, _, _ in SIDES:
        root = pair / "games" / role
        rows = ledger(root)
        peak = peaks[role]
        selected = set(range(split - 32, ready[role] + 1, 4))
        selected.update(min(tick, peak["frame"]) for tick in fast)
        selected.add(peak["frame"])
        samples[role] = {r["frame"]: (r, jpeg) for r, jpeg in frames(root / "decisions.zst", rows)
                         if r["frame"] in selected}
        assert set(samples[role]) == selected
        assert sha256(samples[role][peak["frame"]][1]).hexdigest() == peak["sha256"]
    assert samples["parent"][split][1] == samples["trial"][split][1]
    assert fork["position"] + 60 == fork["stairs"]
    assert fork["proposed"] == "ArrowUp" and fork["chosen"] == "ArrowDown"
    final = [fork[r]["exit_hud"] for r, _, _ in SIDES]
    saved = final[1]["battery"] - final[0]["battery"]
    lead = (ready["parent"] - ready["trial"]) / 20
    assert saved > 0 and lead > 0 and final[0]["nutrients"] == final[1]["nutrients"]
    host = "MAC" if label.startswith("mac-") else "UBUNTU"
    floor = final[0]["floor"]
    stamp = f"NOVEMBER 13     /     {host}     /     HALF SPEED"

    def compare(tick, title, subtitle, heading=stamp):
        image, draw = canvas(title, subtitle, heading)
        for i, (role, _, _) in enumerate(SIDES):
            row = samples[role][min(tick, ready[role])]
            pane(image, draw, i, row, center, ready[role])
        return image

    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(destination)]
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def hold(image, n):
            nonlocal count
            data = image.tobytes()
            for _ in range(n):
                encoder.stdin.write(data)
            count += n

        for tick in range(split - 32, split, 4):
            hold(compare(tick, "The stairs are right there.",
                         "Watch the outlined player. Each step costs one unit of charge."), 4)
        hold(compare(split, "Same picture. Opposite choices.",
                     "Four landings on the same two squares. The new player heads for the stairs.",
                     f"NOVEMBER 13     /     {host}     /     PAUSED"), 35)
        end = max(ready.values())
        for tick in range(split + 4, end, 4):
            hold(compare(tick, f"Who gets to floor {floor} first?",
                         "Each camera stops when its player reaches the next floor."), 4)
        hold(compare(end, f"Floor {floor}, {lead:.1f} seconds sooner.",
                     f"The new player saved {saved} units of charge and kept all {final[1]['nutrients']} nutrients.",
                     f"NOVEMBER 13     /     {host}     /     FIRST ARRIVALS"), 39)
        for tick in fast:
            hold(overview(samples, tick, peaks, host), 1)
        hold(overview(samples, finish, peaks, host, freeze=True), 45)
        hold(scores(results), 60)
    if encoder.returncode:
        raise RuntimeError("Encoding failed")
    return dict(case=label, split=split, first_arrivals=ready, saved_charge=saved, lead_s=lead,
                peaks={r: p['frame'] for r, p in peaks.items()}, duration_s=count / FPS,
                sha256=sha256(destination.read_bytes()).hexdigest(),
                pictures={r: {str(k): v[0]["image_sha256"] for k, v in shots.items()}
                          for r, shots in samples.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("pair", type=Path)
    cli.add_argument("label", choices=("mac-nov13", "ubuntu-nov13"))
    cli.add_argument("destination", type=Path)
    print(json.dumps(movie(**vars(cli.parse_args())), indent=2))
