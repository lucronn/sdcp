"""Build the scorecard from the four games' own Mac practice pictures."""

from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from companion import check, contents

HERE = Path(__file__).resolve().parent


def render(games):
    files = contents(HERE / "mac-public.tar.xz")
    race, maze, cave, flight = (
        games[g]["pictured"]
        for g in ("off_line", "blarglike", "cavebots", "asteroid_capitalist")
    )
    cave_report = json.loads(files["games/cavebots/practice.json"])
    battle = cave_report["cave_survival"]["best_battle_hud_interval"]
    cave_image = battle["images"]["end"]["image"] if battle else "last-hud.jpg"
    panels = [
        ("Off Line", "off_line/race-peak.jpg", f"Best score {race['points']:,}"),
        ("Blarglike", "blarglike/best.jpg", f"Best score {maze['points']:,}"),
        (
            "Cavebots",
            "cavebots/" + cave_image,
            f"{cave['paid_buildings']} verified builds   ·   {cave['longest_observed_battle_s']:g} s of continuous battle",
        ),
        (
            "Asteroid Capitalist",
            "asteroid_capitalist/last-hud.jpg",
            f"Confirmed earnings ${flight['dollars']:,}   ·   last balance ${flight['last_dollars']:,}",
        ),
    ]
    canvas = Image.new("RGB", (1024, 786), "#f8f7f2")
    draw = ImageDraw.Draw(canvas)

    def text(at, words, size):
        draw.text(at, words, font=ImageFont.load_default(size=size), fill="#253032")

    text((22, 13), "Ten minutes in each public game", 32)
    text((22, 59), "Mac practice · Scores and game states read from the screen", 19)
    for index, (title, filename, caption) in enumerate(panels):
        x, y = 22 + (index % 2) * 500, 102 + (index // 2) * 338
        text((x, y), title, 24)
        text((x, y + 34), caption, 17)
        with Image.open(BytesIO(files["games/" + filename])) as original:
            image = ImageOps.contain(
                original.convert("RGB"), (478, 250), Image.Resampling.LANCZOS
            )
        draw.rectangle((x, y + 70, x + 477, y + 319), fill="#172025")
        canvas.paste(
            image, (x + (478 - image.width) // 2, y + 70 + (250 - image.height) // 2)
        )
    canvas.save(HERE / "four-screens.jpg", quality=92)


if __name__ == "__main__":
    render(check()["games"])
