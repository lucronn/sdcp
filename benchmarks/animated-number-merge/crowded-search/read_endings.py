"""Keep both printed counters and the frame used to read each saved game's score."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[2] / "site/fonts/dm-sans.ttf"


def capture(root):
    page = Image.new("RGB", (834, 449), "#f7f4ec")
    draw = ImageDraw.Draw(page)
    font = ImageFont.truetype(str(FONT), 19)
    small = ImageFont.truetype(str(FONT), 16)
    records = {}
    for i, name in enumerate(("a-previous", "a-trial", "b-previous", "b-trial")):
        folder = root / ("crowded-" + name)
        timeline = json.loads((folder / "timeline.json").read_bytes())
        result = json.loads((folder / "result.json").read_bytes())
        missing = sorted(set(range(4, 1800, 4)) - {r["frame"] for r in timeline})
        assert missing == result["missing"] and result["turns"] + len(missing) == 449
        record = timeline[-1]
        raw = (folder / "last.jpg").read_bytes()
        assert sha256(raw).hexdigest() == record["picture"] and record["frame"] == 1796
        crop = (405, 82, 675, 145)
        header = Image.open(BytesIO(raw)).crop(crop).resize((405, 94), Image.Resampling.LANCZOS)
        y = 14 + 109 * i
        course, role = name.split("-")
        draw.text((18, y + 10), f"Save {course.upper()}  ·  {'Current player' if role == 'previous' else 'Deeper search'}", fill="#152b24", font=font)
        draw.text((18, y + 48), "Last delivered picture  ·  89.8 s", fill="#50645b", font=small)
        page.paste(header, (399, y))
        review = dict(frame=record["frame"], picture=record["picture"], crop=crop,
                      automatic=record["panels"], original_best=None)
        if name == "a-previous":
            earlier = timeline[-2]
            assert earlier["frame"] == 1792
            with tarfile.open(folder / "original-game.tar.gz") as archive:
                evidence = archive.extractfile("pictures/" + earlier["picture"] + ".jpg").read()
            assert sha256(evidence).hexdigest() == earlier["picture"]
            Image.open(BytesIO(evidence)).crop(crop).resize((540, 126)).save(HERE / "before-final-merge.png")
            review.update(previous_frame=earlier["frame"], previous_picture=earlier["picture"],
                          previous_score=15192, pictured_addition=4)
        # Two separately printed boxes. For A/current the last +4 overlays the left digits.
        value = {"a-previous":15196, "a-trial":15156, "b-previous":20920, "b-trial":20920}[name]
        review["original_best"] = value
        review["method"] = ("last printed BEST, prior SCORE and last visible +4" if name == "a-previous"
                            else "visual transcription of both final boxes")
        result["reviewed_score"] = value
        result["score_review"] = review
        records[name] = result
    for course in ("a", "b"):
        a, b = (records[course + "-" + r] for r in ("previous", "trial"))
        assert (a["seed"], a["opening"], a["start"]) == (b["seed"], b["opening"], b["start"])
    page.save(HERE / "last-counters.png")
    return records


if __name__ == "__main__":
    print(json.dumps(capture(Path(sys.argv[1])), indent=2))
