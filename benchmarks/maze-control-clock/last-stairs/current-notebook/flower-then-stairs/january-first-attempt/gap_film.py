"""Show the five absent decisions and the measured one-second shift on the two control cameras."""

from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from january_window import window
from three_players import closeup, font, read, write_video, DIM, GOLD, GREEN, INK
from align_gap import align, turns


def make_film(source, older, local, output):
    sys.path.insert(0, str(source.resolve()))
    previous_sha = read(HERE.parents[2] / "archives.json")[older.name]["sha256"]
    local_sha = read(HERE / "archive.json")["sha256"]
    old_log, new_log = turns(older, previous_sha), turns(local, local_sha)
    gap = align(old_log, new_log)
    if gap != read(HERE / "gap-alignment.json"):
        raise ValueError("Camera alignment differs from the original logs")
    missing = gap["missing_frames"]
    offset = gap["offset_frames_from_gap"]
    before = missing[0] - 4
    start = round(20 * gap["local_seconds_of_equal_suffix"][0])
    matched = range(start, start + 40, 4)
    # The missing local turns have no decision picture. Leave their panel empty.
    sequence = [(before, before, "start", 32)]
    sequence.extend((f, f, "gap", 7) for f in missing)
    sequence.extend([(missing[-1]+4, missing[-1]+4, "back", 23), (start, start, "same clock", 27)])
    sequence.extend((f-offset, f, "shifted", 20 if f == start else 5) for f in matched)
    sequence.append((max(new_log)-offset, max(new_log), "end", 35))
    cameras = [(older, previous_sha, old_log), (local, local_sha, new_log)]
    with TemporaryDirectory() as tmp:
        photos = Path(tmp)
        tracks = []
        for i, (archive, sha, log) in enumerate(cameras):
            requested = sorted({shot[i] for shot in sequence if shot[i] in log})
            rows = window(archive, sha, ["january-released"], photos, requested)["january-released"]
            tracks.append({r["frame"]: r for r in rows})

        @lru_cache(maxsize=16)
        def photo(key):
            return closeup(photos / (key + ".jpg"))

        def frames():
            for left, right, phase, hold in sequence:
                pair = [tracks[0].get(left), tracks[1].get(right)]
                if phase in ("shifted", "end"):
                    # The timestamps differ. The game must have sent identical picture bytes and actions.
                    if any(pair[0][k] != pair[1][k] for k in ("picture", "tool", "params", "hud")):
                        raise ValueError("The aligned pictures or inputs differ")
                canvas = Image.new("RGB", (1280, 720), "#101b24")
                draw = ImageDraw.Draw(canvas)
                draw.text((28, 17), "Five turns went missing", font=font(44, True), fill=INK)
                draw.text((28, 82), "Two January maze recordings. The player is outlined in gold.", font=font(23), fill=DIM)
                for i, (row, frame, label) in enumerate(zip(pair, (left,right), ("Earlier control", "Local control"))):
                    x = 28 + 626*i
                    draw.text((x, 131), label, font=font(27, True), fill=INK)
                    draw.text((x+594, 137), f"{frame/20:.1f} s", font=font(24), fill=DIM, anchor="ra")
                    if row is None:
                        draw.rounded_rectangle((x, 180, x+597, 553), radius=8, fill="#1e2e39")
                        draw.text((x+299, 350), "No decision recorded", font=font(31, True), fill=GOLD, anchor="mt")
                    else:
                        canvas.paste(photo(row["picture"]), (x, 180))
                        action = row["params"].get("key", "Wait").removeprefix("Arrow")
                        score = row["hud"]["score"]
                        draw.text((x, 562), f"{score:,} points", font=font(29, True), fill=GREEN)
                        draw.text((x+594, 565), action, font=font(24, True), fill=GOLD, anchor="ra")
                if phase == "start":
                    caption = (f"Both chose to wait. The replies took {old_log[before]['relay_ms']:.0f} ms "
                               f"and {new_log[before]['relay_ms']:.0f} ms.")
                elif phase == "gap":
                    caption = f"Missing turn {missing.index(right)+1} of {len(missing)}. The game clock kept running."
                elif phase == "back":
                    caption = "The next local reply arrived on a different picture."
                elif phase == "same clock":
                    caption = "At the same game time the two cameras show different positions."
                elif phase == "end":
                    caption = f"The last {gap['consecutive_equal_at_end']} local decisions all matched one second later."
                else:
                    caption = "Compare each local turn with the earlier run one second before. Picture and move match."
                draw.text((28, 651), caption, font=font(25), fill=INK)
                yield canvas.tobytes(), hold
        write_video(output, frames())


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("source", "earlier", "local", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    make_film(a.source, a.earlier, a.local, a.output)
