"""Make a short side-by-side from the first native clocks at matching game times."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[1] / "ten-minutes"
sys.path.insert(0, str(TEN))
from audit import ledger

film = run_path(str(TEN / "film.py"))
scene, panel, view, sampled, font = (film[k] for k in ("scene", "panel", "view", "sampled", "font"))
SIDES = (("parent", "Previous player", "#a9c7ff"), ("trial", "Revised player", "#84e0ae"))


def card(title, sub, footer, shots, *, sides=SIDES):
    image, draw = scene(title, sub)
    for i, ((role, label, color), (row, jpeg, last)) in enumerate(zip(sides, shots, strict=True)):
        hud = row.get("hud")
        line = (
            f"Floor {hud['floor']}     {hud['nutrients']} nutrients     {hud['battery']} battery"
            if hud
            else "Waiting for the board"
        )
        panel(image, draw, i, label, color, view(jpeg, row.get("maze_tiles")), line, last)
    draw.text((47, 675), footer, font=font(22), fill=film["DIM"])
    return image.tobytes()


def arrows(records, comparison):
    day = comparison["pairs"]["diagnostic"]
    first = day["first_different_action"]
    original = json.loads((HERE / "original-candidate.json").read_bytes())
    if (
        not first
        or not first["same_picture"]
        or first["released"] != ["press_key", original["original"]]
        or first["trial"] != ["press_key", original["candidate"]]
    ):
        return
    branch = first["frame"]
    for role, _, _ in SIDES:
        if (
            day["players"][role]["pictures"].get("decision_" + str(branch), {}).get("jpeg")
            != original["jpeg"]
        ):
            return
    start = max(4, branch - 8)
    last = min(
        2396,
        max(
            branch + 24,
            max(
                side["pictures"].get("floor_15", {"frame": branch})["frame"]
                for side in day["players"].values()
            )
            + 4,
        ),
    )
    wanted = set(range(start, last + 1, 4))
    shots = []
    for role, _, _ in SIDES:
        folder = records / "diagnostic" / role
        shots.append(sampled(folder, ledger(folder), wanted))
    for left, right in zip(*shots, strict=True):
        frame = left[0]["frame"]
        assert frame == right[0]["frame"]
        label = "Both players take the first step." if frame < branch else "The flower has moved."
        footer = "Yellow robot   ·   Pink flower   ·   Gray stairs"
        if frame == branch:
            footer = "The first step used one battery. The flower is still three walking steps away."
        elif frame > branch:
            label = "What happened after the turn?"
            footer = (
                "Same game clock in both panels. Every picture and arrow comes from the original run."
            )
        panels = [
            (row, jpeg, row["key"].removeprefix("Arrow") if row.get("key") else "Wait")
            for row, jpeg, _ in (left, right)
        ]
        data = card(
            label,
            f"October 19, 2033    ·    {left[0]['seconds']:.1f} seconds into a two-minute game",
            footer,
            panels,
        )
        yield from [data] * (34 if frame == branch else 15 if frame in (start, last) else 6)


def scorecard(records, comparison, case, field, title, footer):
    pair = comparison["pairs"][case]
    shots = []
    for role, _, _ in SIDES:
        folder = records / case / role
        side = pair["players"][role]
        selection = side["pictures"].get(field) or side["pictured_peak"]
        row, jpeg, _ = next(sampled(folder, ledger(folder), {selection["frame"]}))
        bottom = (
            f"{row['seconds']:.1f} game seconds"
            if field == "floor_15"
            else f"{selection['score']} points"
        )
        shots.append((row, jpeg, bottom))
    return card(title, pair["date"] + "    ·    Native Ubuntu practice", footer, shots)


def successful_chase(control):
    proof = json.loads((HERE / "short-result.json").read_bytes())
    assert proof["qualified"] and proof["same_actions_and_pictures"]
    event = proof["sides"]["trial"]["confirmed"]
    start, gain, ascent = (event[key] for key in ("approach", "pickup", "ascent"))
    folder = control / "trial"
    wanted = set(range(start["frame"], ascent["frame"] + 1, 4))
    samples = list(sampled(folder, ledger(folder), wanted))
    first, first_image, _ = samples[0]
    assert first["image_sha256"] == start["jpeg"]
    left = (first, first_image, f"{first['seconds']:.1f} s   ·   Start the chase")
    sides = (("start", "First decision", "#a9c7ff"), ("later", "What the robot saw next", "#84e0ae"))
    for row, jpeg, _ in samples[1:]:
        is_gain = row["frame"] == gain["frame"]
        if is_gain:
            assert row["image_sha256"] == gain["jpeg"]
        if row["frame"] == ascent["frame"]:
            assert row["image_sha256"] == ascent["jpeg"]
        status = (
            "Flower collected"
            if is_gain
            else "Next floor"
            if row["frame"] == ascent["frame"]
            else "In play"
        )
        shots = (left, (row, jpeg, f"{row['seconds']:.1f} s   ·   {status}"))
        frame = card(
            "What if the chase is worth it?",
            "Revised player    ·    14-second practice control on Mac",
            "Both players kept chasing, collected the flower, and made it upstairs.",
            shots,
            sides=sides,
        )
        yield from [frame] * (23 if is_gain or row["frame"] == ascent["frame"] else 3)


def render(records, results, destination, control=None):
    comparison = json.loads(results.read_bytes())
    pair = comparison["pairs"]["diagnostic"]["players"]
    a, b = (pair[role]["arrows_on_floor_14"] for role, _, _ in SIDES)

    def pictures():
        yield from arrows(records, comparison)
        if all("floor_15" in pair[role]["pictures"] for role, _, _ in SIDES):
            yield from [
                scorecard(
                    records,
                    comparison,
                    "diagnostic",
                    "floor_15",
                    "At the next floor",
                    f"Floor 14 took {a} arrows for the previous player and {b} for the revised player.",
                )
            ] * 38
        if control is not None:
            yield from successful_chase(control)
        for case, title in (
            ("diagnostic", "How did the two-minute game end?"),
            ("pickup", "The historical pickup board"),
            ("fresh", "A fresh daily maze"),
        ):
            yield from [
                scorecard(
                    records,
                    comparison,
                    case,
                    None,
                    title,
                    "Highest score visible on each player's screen during the full two-minute clock.",
                )
            ] * 32

    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "10",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(destination),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in pictures():
            encoder.stdin.write(frame)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Replay encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("records", "results", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument(
        "--control", type=Path, help="Paired 14-second game folders for the live pickup segment"
    )
    args = cli.parse_args()
    render(args.records, args.results, args.output, args.control)
