"""Mark the two actual paddle estimates on the wider game's delivered picture."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

from score import HERE, episode, read


def render(runtime):
    sys.path.insert(0, str(runtime.resolve()))
    import agent
    import paddle

    ids = read(HERE / "enclosed-paddle/identity.json")
    assert (
        sha256((runtime / "paddle.py").read_bytes()).hexdigest()
        == ids["candidate_paddle"]
    )
    game = episode("B", "installed")
    key = game.by_frame[76]
    jpg = game.images[key]
    raw = Image.open(BytesIO(jpg)).convert("RGB")
    # Show the field, the margin below it and both candidates at the same scale.
    area = (248, 40, 846, 570)
    scene = Image.new("RGB", (1040, 600), "#122529")
    scene.paste(raw.crop(area), (20, 45))
    ink = ImageDraw.Draw(scene)
    fonts = HERE.parents[2] / "site/fonts"
    title = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 32)
    body = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 22)
    ink.text((644, 85), "Which is the paddle?", font=title, fill="#fff8eb")
    ink.text((645, 140), "Court B, 3.80 seconds", font=body, fill="#bbced1")
    outputs = {}
    for enclosed, name, color, label_y in (
        (False, "Lowest shape", "#ffb4a0", 345),
        (True, "Inside the walls", "#8ee9c5", 225),
    ):
        gray, shape, _ = paddle.court_picture(
            jpg,
            "bottom",
            agent.game_thumbnail,
            agent.component_boxes,
            enclosed=enclosed,
        )
        sx, sy = raw.width / gray.width, raw.height / gray.height
        x, y = (shape.x + 0.5) * sx, (shape.y + 0.5) * sy
        dx, dy = shape.width * sx / 2 + 4, shape.height * sy / 2 + 3
        left, top = 20 - area[0], 45 - area[1]
        box = (x - dx + left, y - dy + top, x + dx + left, y + dy + top)
        ink.rectangle(box, outline=color, width=3)
        ink.line(
            [(box[2], box[1]), (620, box[1]), (635, label_y + 13)], fill=color, width=2
        )
        ink.text((647, label_y), name, font=title, fill=color)
        ink.text(
            (648, label_y + 45), f"Thumbnail y = {shape.y:g}", font=body, fill="#fff8eb"
        )
        outputs[name] = dict(
            thumbnail=list(gray.size),
            x=shape.x,
            y=shape.y,
            width=shape.width,
            height=shape.height,
        )
    scene.save(HERE / "which-paddle.jpg", quality=92)
    return dict(frame=76, jpeg=key, estimates=outputs)


if __name__ == "__main__":
    print(json.dumps(render(Path(sys.argv[1])), indent=2))
