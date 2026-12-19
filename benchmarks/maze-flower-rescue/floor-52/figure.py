"""Draw both approaches on the same original July game picture."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def render():
    evidence = json.loads((HERE / "measurements.json").read_bytes())["opening_choice"]
    with Image.open(HERE / "floor-50-turn.jpg") as original:
        board = original.convert("RGB")
    tile = min(board.width / 30, board.height / 22)
    left = (board.width - 30 * tile) / 2
    top = (board.height - 20 * tile) / 2
    region = (round(left + 5 * tile), round(top + 6 * tile),
              round(left + 13 * tile), round(top + 15 * tile))
    patch = board.crop(region).resize((320, 360), Image.Resampling.LANCZOS)

    def center(cell, origin):
        x = left + (cell % 30 + 0.5) * tile
        y = top + (cell // 30 + 0.5) * tile
        return (round(origin + (x - region[0]) * 320 / (region[2] - region[0])),
                round(82 + (y - region[1]) * 360 / (region[3] - region[1])))

    image = Image.new("RGB", (692, 504), "#1a222a")
    draw = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=23)
    body = ImageFont.load_default(size=17)
    draw.text((17, 12), "Seven steps to the same flower", font=title, fill="white")
    alternative = max(evidence["possible_sides_on_recorded_flower_positions"],
                      key=lambda side: side["exit_charge"])
    panels = ((17, "Played", evidence["actual_walk"], "#efb96c", "5 charge at the next floor"),
              (355, "On the recorded flower path", alternative["walk"], "#74d9bc", "7 charge on a route to the stairs"))
    for origin, heading, route, color, outcome in panels:
        image.paste(patch, (origin, 82))
        draw.text((origin, 53), heading, font=body, fill="white")
        line = [center(cell, origin) for cell in (evidence["player"], *route)]
        draw.line(line, fill=color, width=4, joint="curve")
        x,y = line[-1]
        draw.ellipse((x-5, y-5, x+5, y+5), fill=color)
        pickup = center(evidence["pickup_cell"], origin)
        draw.line(((x,y),pickup), fill=color, width=2)
        x,y = pickup
        draw.ellipse((x-9, y-9, x+9, y+9), outline=color, width=3)
        draw.text((origin, 455), outcome, font=body, fill=color)
    draw.text((17, 482), "The ring marks the flower's later pickup cell on the starting picture.", font=ImageFont.load_default(size=14), fill="#c5cfd8")
    image.save(HERE / "approaches.png")


if __name__ == "__main__":
    render()
