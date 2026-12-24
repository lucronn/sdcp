"""Render the paired final turns from the original dated game pictures."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OLD = HERE.parent
sys.path.insert(0, str(OLD))
from three_players import closeup, write_video
from film import font, DIM, GOLD, GREEN, INK
from camera import read_panel, score_panel


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as src:
        return file_digest(src, "sha256").hexdigest()


def episode(clips, name, group):
    evidence = HERE / "native" / group / name
    scores = read(evidence / "scores.json")
    archive = clips / group / (name + ".tar.gz")
    assert digest(archive) == read(evidence / "receipt.json")["closing_sha256"]
    with TemporaryDirectory() as directory:
        root = Path(directory)
        with tarfile.open(archive) as src:
            src.extractall(root, filter="data")
        controls = {
            role: {t["frame"]: t for t in turns}
            for role, turns in read(root / "turns.json").items()
        }
        roles = ("release", "trial")
        shared = sorted(controls["release"].keys() & controls["trial"].keys())
        event = (scores["comparison"]["first_different_control"] or {}).get("frame")

        @lru_cache(maxsize=32)
        def picture(key):
            path = root / "pictures" / (key + ".jpg")
            raw = path.read_bytes()
            assert sha256(raw).hexdigest() == key
            return closeup(path), read_panel(score_panel(raw))

        clock_label = (
            "Last six game seconds"
            if scores["complete_clock"]
            else "Closing pictures from an incomplete clock"
        )
        for frame in shared:
            image = Image.new("RGB", (1280, 720), "#101b24")
            d = ImageDraw.Draw(image)
            d.text((30, 20), f"{name.capitalize()} maze", font=font(45, True), fill=INK)
            d.text(
                (1250, 31),
                f"{frame / 20:.1f} s",
                font=font(31, True),
                fill=INK,
                anchor="ra",
            )
            d.text(
                (30, 90),
                clock_label + "    /    Gold marks the player. Green marks the stairs.",
                font=font(23),
                fill=DIM,
            )
            for x, role, title in zip(
                (28, 654), roles, ("Selected notebook", "Flower and stairs")
            ):
                turn = controls[role][frame]
                photo, hud = picture(turn["picture"])
                d.text((x, 145), title, font=font(28, True), fill=INK)
                image.paste(photo, (x, 191))
                text = f"{hud['score']:,} points" if hud else "Changing floor"
                d.text((x, 583), text, font=font(31, True), fill=GREEN)
                if hud:
                    d.text(
                        (x, 627),
                        f"Floor {hud['floor']}  ×  {hud['nutrients']} nutrients",
                        font=font(21),
                        fill=DIM,
                    )
                key = turn["params"].get("key", turn["tool"]).removeprefix("Arrow")
                d.text((x + 596, 590), key, font=font(22, True), fill=GOLD, anchor="ra")
            values = [scores["comparison"][r]["best"] for r in roles]
            caption = "Highest score held for two readings   " + "  /  ".join(
                f"{a['score']:,}" if a else "unread" for a in values
            )
            if (
                frame == event
                and controls["release"][frame]["picture"]
                == controls["trial"][frame]["picture"]
            ):
                caption = "Same picture. This is the first move the players choose differently."
            d.text((30, 674), caption, font=font(23), fill=DIM)
            hold = 22 if frame == event else 16 if frame == shared[-1] else 2
            yield image.tobytes(), hold


def frames(clips):
    verdict = read(HERE / "qualification.json")
    for name in ("march", "may", "january"):
        yield from episode(clips, name, verdict["chosen"][name])
    image = Image.new("RGB", (1280, 720), "#101b24")
    d = ImageDraw.Draw(image)
    d.text((32, 22), "Six practice mazes", font=font(45, True), fill=INK)
    d.text(
        (34, 94),
        "Highest score held across two original decision pictures",
        font=font(23),
        fill=DIM,
    )
    for x, title in zip(
        (42, 345, 650, 950),
        ("Layout", "Selected notebook", "Flower and stairs", "Full clocks"),
    ):
        d.text((x, 167), title, font=font(23, True), fill=DIM)
    for i, name in enumerate(
        ("january", "october", "may", "november", "august", "march")
    ):
        row = verdict["attempts"][name][verdict["chosen"][name]]
        y = 227 + i * 63
        d.text((42, y), name.capitalize(), font=font(27), fill=INK)
        for x, r in ((345, "release"), (650, "trial")):
            score = row["scores"][r]
            d.text(
                (x, y),
                f"{score:,}" if score is not None else "Unread",
                font=font(27, True),
                fill=GREEN,
            )
        d.text(
            (950, y),
            "Complete" if row["complete_clock"] else "Incomplete",
            font=font(25),
            fill=INK,
        )
    d.text(
        (34, 650),
        "Scheduled game time was ten minutes for January and two for each other board.",
        font=font(23),
        fill=DIM,
    )
    yield image.tobytes(), 54


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("clips", "participant_source", "kit", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument(
        "--board", choices=("january", "october", "may", "november", "august", "march")
    )
    parser.add_argument("--attempt", choices=("first", "repeat"), default="first")
    a = parser.parse_args()
    sys.path[:0] = [str(a.participant_source.resolve()), str(a.kit.resolve())]
    clips = a.clips.resolve()
    pictures = episode(clips, a.board, a.attempt) if a.board else frames(clips)
    write_video(a.output.resolve(), pictures)
