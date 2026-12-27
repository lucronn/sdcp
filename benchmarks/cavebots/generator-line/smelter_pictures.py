"""Compare each full-August smelter offer with the first changed stone-counter picture."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def compare(root, scorecard, source, output):
    sys.path.insert(0, str(source))
    from cave_practice import read_scene, cave_number
    pairs = []
    pictures = []
    for role, folder in (("parent", "selected"), ("trial", "trial")):
        directory = root / "full-august" / folder
        turns = {r["frame"]: r for r in map(json.loads, (directory/"turns.jsonl").read_text().splitlines())}
        for purchase in scorecard["cases"]["full-august"][role]["purchases"]:
            if purchase["recipe"] != "smelter" or purchase["changed_frame"] is None:
                continue
            x, y = purchase["point"]
            cells, photos = [], []
            for prefix, frame in (("order", purchase["frame"]), ("counter", purchase["changed_frame"])):
                path = directory / f"{prefix}-{frame}.jpg"
                data = path.read_bytes()
                digest = sha256(data).hexdigest()
                assert digest == turns[frame]["image_sha256"]
                scene, _, hud = read_scene(data)
                assert scene == "battle"
                inventory = [cave_number(hud, offset) for offset in (123, 416, 749)]
                photos.append(dict(file=path.name, frame=frame, sha256=digest, inventory=inventory))
                with Image.open(BytesIO(data)) as full:
                    scale = full.width / 960
                    rect = tuple(round(n * scale) for n in (x-5, y+27, min(960,x+394), y+80))
                    crop = full.crop(rect)
                    cells.append(crop.resize((round(crop.width / scale * 1.18), 63), Image.Resampling.LANCZOS))
            assert photos[0]["inventory"] == purchase["inventory"] and photos[1]["inventory"][2] == purchase["stone_after"]
            pairs.append(dict(role=folder, order=photos[0], after=photos[1], exact_stone_debit=purchase["confirmed"]))
            pictures.append(cells)

    fonts = HERE.parents[2] / "site/fonts"
    font = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 16)
    image = Image.new("RGB", (990, 64+132*len(pairs)), "#f4f5f2")
    draw = ImageDraw.Draw(image)
    draw.text((14, 10), "August smelters · same position before and after Q", fill="#102323", font=font)
    for x, text in ((14, "Offer"), (505, "First changed stone counter")):
        draw.text((x, 36), text, fill="#24534e", font=font)
    for i, (pair, crops) in enumerate(zip(pairs, pictures, strict=True)):
        top = 64+i*132
        for x, key, crop in zip((14, 505), ("order", "after"), crops, strict=True):
            data = pair[key]
            draw.text((x,top), f"{pair['role']} · {data['frame']/20:.1f} s", fill="#243636", font=font)
            image.paste(crop, (x,top+24))
            energy, iron, stone = data["inventory"]
            draw.text((x,top+92), f"Energy {energy}    Iron {iron}    Stone {stone}", fill="#243636", font=font)
    image.save(output)
    return pairs


if __name__ == "__main__":
    root, card, source, out = map(Path, sys.argv[1:])
    print(json.dumps(compare(root, json.loads(card.read_bytes()), source, out), indent=2))
