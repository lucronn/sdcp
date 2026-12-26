"""Show both predictions on the same original road movie, then show the two live cars."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw

from run import HERE, ROLES, read, save
from compare import ledgers
from forecast import center_y, matched, pictured_marks

style = run_path(str(HERE.parent / "remember-failed-road/film.py"))
FPS = 20
SIZE = 426
NORMAL = 256


class Camera:
    def __init__(self, game):
        self.frames = ledgers(game)[0]
        self.folder = game / "pictures"

    @lru_cache(maxsize=64)
    def jpeg(self, tick):
        key = self.frames[tick]
        raw = (self.folder / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    @lru_cache(maxsize=64)
    def picture(self, tick):
        from agent import track_image

        return track_image(self.jpeg(tick)).resize((SIZE, SIZE), Image.Resampling.NEAREST)


def box(draw, b, offset, ink):
    left, top, right, bottom = b
    coords = tuple(
        round(value * SIZE / NORMAL) for value in (left - 2, top + offset - 2, right + 1, bottom + offset + 1)
    )
    draw.rectangle(coords, outline="#fafcfb", width=5)
    draw.rectangle(coords, outline=ink, width=2)


def wording(reply):
    if reply[0] == "skip":
        return "Coast"
    if reply[0] != "sequence":
        return reply[0].replace("_", " ")
    steps = []
    for leg in reply[1]["steps"]:
        if leg["duration_frames"] <= 0:
            continue
        key = "+".join(s.removeprefix("Arrow") for s in leg["keys"]) or "Coast"
        steps.append(key + " × " + str(leg["duration_frames"]))
    return "  /  ".join(steps) if steps else "Coast"


def fresh_scorecard(scores):
    page = Image.new("RGB", (1000, 634), "#131c20")
    pen = ImageDraw.Draw(page)

    def put(x, y, text, size, bold=False, ink="#f4f0e4", anchor="la"):
        pen.text((x, y), text, anchor=anchor, font=style["font"](size, bold), fill=ink)

    put(50, 35, "What happened on four new roads", 35, True)
    put(50, 94, "Four minutes per driver on each road. The numbers are the best points in one life.", 22)
    for x, label in ((505, "Previous"), (743, "Recent-frame"), (944, "Change")):
        put(x, 178, label, 22, True, "#9bdfd1", "ra")
    for index, (case, points) in enumerate(scores.items()):
        y = 233 + index * 72
        pen.line((50, y - 12, 946, y - 12), fill="#3e5255", width=1)
        put(50, y, "Road " + case[-1].upper(), 26, True)
        put(505, y, f"{points['release']:,}", 26, False, anchor="ra")
        put(743, y, f"{points['trial']:,}", 26, False, anchor="ra")
        change = points["trial"] - points["release"]
        put(944, y, f"{change:+,}" if change else "0", 26, True, anchor="ra")
    deltas = [v["trial"] - v["release"] for v in scores.values()]
    put(
        50,
        551,
        f"The trial scored higher on {sum(d > 0 for d in deltas)}, tied on {deltas.count(0)} and scored lower on {sum(d < 0 for d in deltas)}.",
        24,
    )
    return page


def steering_case(native):
    for case in ("fresh-a", "fresh-b", "fresh-c", "fresh-d"):
        row = native[case]
        if (
            row["roles"]["trial"]["best"] < row["roles"]["release"]["best"]
            and row["first_different_request"] is not None
            and row["first_different_picture"] is not None
        ):
            return case
    return "stock"


def render(devroot, raceroot, native, source, kit, dest):
    sys.path[:0] = [str(source), str(kit)]
    dev = native["development"]
    case = steering_case(native)
    race = native[case]
    opts = [(event, target) for event in dev["forecast"]["changes"] for target in event["targets"]]
    event, target = max(opts, key=lambda pair: pair[1]["release_error"] - pair[1]["trial_error"])
    start = event["frame"]
    end = target["end_frame"]
    view = Camera(devroot / "development-release")
    assert view.frames[start] == event["picture"] and view.frames[end] == target["end_picture"]
    intermediate = None
    marks = pictured_marks(view.jpeg(start))
    index = marks.index(tuple(target["start"]))
    for tick in range(start + 1, end + 1):
        previous = marks
        marks = pictured_marks(view.jpeg(tick))
        index = matched(previous, marks)[index]
        if tick == start + 4:
            motion = center_y(marks[index]) - center_y(target["start"])
            intermediate = dict(
                frame=tick,
                picture=view.frames[tick],
                box=marks[index],
                displacement=motion,
                errors={r: abs(4 * event[r] - motion) for r in ROLES},
            )
    assert intermediate and marks[index] == tuple(target["end"])
    labels = ["Previous estimate", "Recent-frame estimate"]
    draw_frame = style["draw_frame"]
    outputs = []

    def forecasts(tick, heading, caption, lines, show):
        backgrounds = []
        for role, ink in (("release", "#aa2262"), ("trial", "#1e5578")):
            frame = view.picture(tick).copy()
            pen = ImageDraw.Draw(frame)
            if tick == start:
                box(pen, target["start"], 0, "#232b30")
            if show:
                box(pen, target["start"], (end - start) * event[role], ink)
            backgrounds.append(frame)
        return draw_frame(heading, caption, labels, backgrounds, [tick, tick], lines)

    speed = [f"{event[r]:g} pixels per game frame" for r in ROLES]
    error = [
        f"Missed by {target[r + '_error']:g} pixels" if target[r + "_error"] else "Exact match" for r in ROLES
    ]
    outputs.append(
        (
            forecasts(
                start,
                "Where will the orange block be in 0.6 seconds?",
                "Both estimates start from the same organizer camera. The dark outline marks the block.",
                speed,
                False,
            ),
            38,
        )
    )
    outputs.append(
        (
            forecasts(
                start,
                "Two estimates of the same moving block",
                "The outlines farther down the road show where each driver expects the block after 12 frames.",
                speed,
                True,
            ),
            52,
        )
    )
    for tick in range(start + 1, end + 1):
        outputs.append(
            (
                forecasts(
                    tick,
                    "Watch where the block actually lands",
                    "Both panels play the same camera recording. The forecast outlines stay fixed.",
                    speed,
                    True,
                ),
                5,
            )
        )
    outputs.append(
        (
            forecasts(
                end,
                "Where the block landed after 12 frames",
                "Each outline shows the prediction that driver made 0.6 seconds earlier.",
                error,
                True,
            ),
            55,
        )
    )
    changed = race["first_different_request"]
    if changed is not None and race["first_different_picture"] is not None:
        views = [Camera(raceroot / (case + "-" + r)) for r in ROLES]
        assert views[0].frames[changed] == views[1].frames[changed]
        moves = [wording(race["contrast"][r]["reply"]) for r in ROLES]
        names = ["Selected notebook", "Recent-frame notebook"]
        at = lambda tick: [v.picture(tick) for v in views]
        road = "the ten-minute road" if case == "stock" else "new Road " + case[-1].upper()
        outputs.append(
            (
                draw_frame(
                    "The first different move on " + road,
                    "These are two independent games. This is the first time the drivers requested different keys.",
                    names,
                    at(changed),
                    [changed, changed],
                    moves,
                ),
                55,
            )
        )
        until = min(changed + 26, *[max(v.frames) for v in views])
        for tick in range(changed + 1, until + 1):
            outputs.append(
                (
                    draw_frame(
                        "The two cars after that decision",
                        "Each panel now plays its own original organizer camera.",
                        names,
                        at(tick),
                        [tick, tick],
                        moves,
                    ),
                    2,
                )
            )
        best = [f"Best score of {race['roles'][r]['best']:,} points" for r in ROLES]
        peaks = [race["roles"][r]["peak"] for r in ROLES]
        assert all(v.frames[p["frame"]] == p["sha256"] for v, p in zip(views, peaks, strict=True))
        outputs.append(
            (
                draw_frame(
                    "What each driver earned on " + road,
                    "Each camera is paused on the picture that verifies its best score.",
                    names,
                    [v.picture(p["frame"]) for v, p in zip(views, peaks, strict=True)],
                    [p["frame"] for p in peaks],
                    best,
                ),
                50,
            )
        )
    fresh = {
        case: {r: native[case]["roles"][r]["best"] for r in ROLES}
        for case in ("fresh-a", "fresh-b", "fresh-c", "fresh-d")
    }
    outputs.append((fresh_scorecard(fresh), 75))
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1000x634",
        "-r",
        "20",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for frame, count in outputs:
            data = frame.tobytes()
            for _ in range(count):
                process.stdin.write(data)
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Encoding failed")
    return dict(
        host="Ubuntu",
        development_start=start,
        development_end=end,
        picture=event["picture"],
        end_picture=target["end_picture"],
        observed=target,
        next_decision=intermediate,
        release_speed=event["release"],
        trial_speed=event["trial"],
        steering_case=case,
        first_steering_in_clip=changed,
        first_stock_steering=native["stock"]["first_different_request"],
        fresh_best=fresh,
        frames=sum(n for _, n in outputs),
        width=1000,
        height=634,
        fps=FPS,
        sha256=sha256(dest.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("devroot", "raceroot", "report", "source", "kit", "dest", "receipt"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    save(a.receipt, render(a.devroot, a.raceroot, read(a.report), a.source, a.kit, a.dest))
