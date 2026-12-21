"""Show the original JPEG triplet for a right-arrow press on the previous widest court."""

from PIL import Image, ImageDraw, ImageFont

from compare import HERE, game, read


if __name__ == "__main__":
    evidence = next(s for s in read(HERE / "timing.json") if s["sent"] == 3.6)
    actual = game("D", "research")
    fonts = HERE.parents[3] / "site/fonts"

    def font(size, bold=False):
        return ImageFont.truetype(
            str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
        )

    canvas = Image.new("RGB", (1200, 450), "#13252a")
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (28, 19),
        "When does the paddle actually move?",
        font=font(40, True),
        fill="#fff8ed",
    )
    stages = (
        (3.6, "Right arrow requested"),
        (3.8, "Right arrow accepted"),
        (4.0, "Movement visible"),
    )
    for i, ((t, stage), key, center) in enumerate(
        zip(stages, evidence["pictures"], evidence["centers"], strict=True)
    ):
        x = 24 + i * 392
        crop = (
            actual.image(key)
            .crop((510, 332, 766, 451))
            .resize((366, 170), Image.Resampling.LANCZOS)
        )
        canvas.paste(crop, (x, 144))
        draw.text((x, 99), f"{t:.2f} s   {stage}", font=font(23, True), fill="#e6f5f2")
        draw.text(
            (x, 329), f"Paddle center   {center:.1f} px", font=font(22), fill="#b9d8d4"
        )
    draw.text(
        (24, 391),
        "The camera showed the same position at acceptance. One decision later, it had moved 28 pixels.",
        font=font(23),
        fill="#a3eaca",
    )
    canvas.save(HERE / "one-command.jpg", quality=91)
