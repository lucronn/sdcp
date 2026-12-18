"""Draw the original purchase images and the two contestants' actual site decisions."""

from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from verify import HERE, read, summarize


def font(size, bold=False):
    name = "Arial Bold.ttf" if bold else "Arial.ttf"
    for file in (
        Path("/System/Library/Fonts/Supplemental") / name,
        Path("/usr/share/fonts/truetype/dejavu")
        / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ):
        if file.exists():
            return ImageFont.truetype(str(file), size)
    return ImageFont.load_default(size=size)


def draw():
    original = HERE.parent / "cave-three-nine/selection"
    photos = read(original / "games/mac-candidate/source.json")["pictures"]
    parent, trial = (
        summarize("mac-" + role)["payments"][608] for role in ("parent", "scoped")
    )
    assert (
        parent["picture"] == trial["picture"]
        and parent["participant_seen"] is None
        and trial["participant_seen"] == 616
    )
    canvas = Image.new("RGB", (960, 420), "#f4f1e9")
    pen = ImageDraw.Draw(canvas)
    ink, muted = "#18292b", "#455b5c"
    pen.text((36, 24), "One power building, six stone", font=font(37, True), fill=ink)
    for i, (name, caption) in enumerate(
        (
            ("cave_build_offer-608.jpg", "30.4 s    Purchase requested"),
            ("cave_build_spend-616.jpg", "30.8 s    Payment visible"),
        )
    ):
        x = 36 + 454 * i
        pen.text((x, 91), caption, font=font(20), fill=muted)
        src = original / "pictures" / photos[name]
        assert sha256(src.read_bytes()).hexdigest() == src.stem
        with Image.open(src) as im:
            patch = im.crop((1060, 819, 1400, 880)).resize(
                (409, 74), Image.Resampling.NEAREST
            )
        canvas.paste(patch, (x, 129))
    pen.line((36, 235, 922, 235), fill="#8f9e94", width=2)
    for x, label in ((36, "Notebook"), (387, "Stone read"), (690, "Return visits")):
        pen.text((x, 249), label, font=font(18), fill=muted)
    for i, (name, ledger) in enumerate(
        (("Selected", parent), ("Construction-only", trial))
    ):
        y = 289 + 51 * i
        for x, label in (
            (36, name),
            (387, f"{ledger['participant_before']} → {ledger['stone_after']}"),
            (690, str(len(ledger["later_visits"]))),
        ):
            pen.text((x, y), label, font=font(24, True), fill=ink)
    canvas.save(HERE / "purchase.png")


if __name__ == "__main__":
    draw()
