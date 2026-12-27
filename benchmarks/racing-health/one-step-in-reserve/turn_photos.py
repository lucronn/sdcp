"""Show the fresh pair before and after steering and on the original crash tick."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2]/"site/fonts"
ROLES = ("selected", "trial")


def read(path):
    return json.loads(path.read_bytes())


def leading_slot(image):
    """Measure the score label and first digit with the frozen reader's templates."""
    from race_score import CARD_DIGITS, _shape

    red, _, blue = image.split()
    ink = ImageChops.subtract(blue, red)
    prefix = sum(ink.crop((97, 87, 144, 103)).histogram()[55:])
    shape = _shape(ink.crop((148, 87, 157, 103)))
    if shape is None:
        return dict(label_ink=prefix, closest=None)
    ranked = sorted((min((shape ^ ref).bit_count() for ref in group), digit)
                    for digit, group in enumerate(CARD_DIGITS))
    return dict(label_ink=prefix, closest=ranked[0][1], distance=ranked[0][0],
                next_distance=ranked[1][0])


def extract(source, kit):
    sys.path[:0] = [str(source), str(kit)]
    from agent import track_image, track_player, race_colors
    from race_score import read_race_score, read_racing_line

    result = HERE/"results/crash"
    comparison = read(result/"stripe-difference.json")
    earlier = read(HERE/"approach.json")
    decision = earlier["first_change"]
    assert comparison["first_changed_command"] == decision["frame"]
    assert comparison["picture_at_change"] == decision["image"]
    assert comparison["commands"] == [decision["original"], decision["reserve"]]
    move = decision["first_tick"]
    assert comparison["first_different_picture"] == move
    crash = earlier["pictures"][-1]["frame"]
    trial_crash, = read(result/"trial-off_line.audit.json")["race"]["crashes"]
    end = trial_crash["frame"]
    ticks = (move-1, move, crash, end-1, end)
    meta = read(result/"off_line-archive.json")
    with urlopen(meta["url"], timeout=120) as response:
        blob = response.read()
    assert sha256(blob).hexdigest() == meta["sha256"]
    images = {}
    report = {}
    with tarfile.open(fileobj=BytesIO(blob), mode="r:gz") as archive:
        for role in ROLES:
            base = role+"/off_line/"
            packets = json.load(archive.extractfile(base+"pictures.json"))
            keys = {round(t*20): key for packet in packets for t,key in packet["recent"]}
            turns = [json.loads(row) for row in archive.extractfile(base+"turns.jsonl")]
            receipt = next(t for t in turns if t["frame"] == move-1)["previous"]
            assert receipt["ok"] and receipt["tool"] == decision["original" if role=="selected" else "reserve"][0]
            evidence = []
            for frame in ticks:
                key = keys[frame]
                jpeg = archive.extractfile(base+"pictures/"+key+".jpg").read()
                assert sha256(jpeg).hexdigest() == key
                board = track_image(jpeg)
                images[role, frame] = board
                screen, score = read_race_score(board)
                stripe, car = None, None
                if screen == "racing":
                    stripe = read_racing_line(board)
                    colors = race_colors(board)
                    observed = track_player(colors.car, colors.filled)
                    if observed:
                        car = observed[:2]
                evidence.append(dict(frame=frame, jpeg=key, screen=screen, score=score, stripe=stripe, car=car))
            report[role] = dict(receipt=receipt, pictures=evidence,
                                first_digit=leading_slot(images[role,end]))
    assert report["selected"]["pictures"][0]["jpeg"] == report["trial"]["pictures"][0]["jpeg"]
    assert report["selected"]["pictures"][2]["screen"] == "menu"
    assert report["trial"]["pictures"][2]["screen"] == "racing"
    assert report["trial"]["pictures"][-1]["screen"] == "menu"
    assert report["trial"]["pictures"][-2]["score"] == read(result/"trial-off_line.audit.json")["race"]["best"]
    return ticks, images, report


def render(output, ticks, images, report):
    canvas = Image.new("RGB", (1488, 840), "#0f191d")
    draw = ImageDraw.Draw(canvas)
    def label(x, y, text, size, color="#f8f8ef"):
        face = ImageFont.truetype(str(FONTS/"dm-sans-bold.ttf"), size)
        draw.text((x,y), text, font=face, fill=color, anchor="lt")

    label(39, 32, "Two frames farther down the road", 37)
    label(40, 89, "The trial held its position. Its highest score appeared for one frame before the crash screen.", 22, "#acbfc1")
    for index, tick in enumerate(ticks):
        x = 40 + index*288
        label(x, 149, f"{tick/20:.2f} s", 22, "#8fdfbd")
        for side, role in enumerate(ROLES):
            y = 187 + side*326
            canvas.paste(images[role, tick], (x, y))
            shot = report[role]["pictures"][index]
            who = ("Release", "Trial")[side]
            if shot["screen"] == "menu":
                what = "Start screen"
            elif shot["car"] is not None:
                what = "Row "+str(shot["car"][1]) if index < 2 else f'{shot["score"]:,} points'
            else:
                what = "Car obscured"
            label(x, y+270, who+"   /   "+what, 19)
    canvas.save(output)


if __name__ == "__main__":
    ticks, images, report = extract(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    render(Path(sys.argv[3]), ticks, images, report)
    print(json.dumps(report, indent=2))
