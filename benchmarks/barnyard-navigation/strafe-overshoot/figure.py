"""Show each original game crop until the next measured frame from that trial."""

from io import BytesIO
import tarfile

from PIL import Image, ImageDraw, ImageFont
from check import HERE, check, original


def build():
    frames, delays = [], []
    title = ImageFont.load_default(size=23)
    body = ImageFont.load_default(size=18)
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        for direction, record in check().items():
            rows = record["frames"]
            for i, row in enumerate(rows):
                panel = Image.new("RGB", (540, 438), "#172025")
                draw = ImageDraw.Draw(panel)
                draw.text(
                    (20, 11), f"Strafe {direction} and return", font=title, fill="white"
                )
                stage = {"KeyD": "Step right", "KeyA": "Step left"}.get(
                    row["key"], "Keys released"
                )
                draw.text(
                    (20, 47),
                    f"{row['seconds']:.2f} s   /   {stage}",
                    font=body,
                    fill="#d4dadc",
                )
                with Image.open(BytesIO(original(archive, row["file"]))) as source:
                    panel.paste(
                        source.convert("RGB").resize(
                            (500, 320), Image.Resampling.NEAREST
                        ),
                        (20, 76),
                    )
                x0 = 20 + 2 * rows[0]["crate_x"]
                x = 20 + 2 * row["crate_x"]
                draw.line((x0, 361, x0, 370), fill="white", width=3)
                draw.line((x, 373, x, 383), fill="#ffca69", width=3)
                draw.text(
                    (20, 407),
                    f"Crate edge    {row['offset']:+d} px from start",
                    font=body,
                    fill="#ffca69",
                )
                frames.append(panel)
                delays.append(
                    round(1000 * (rows[i + 1]["seconds"] - row["seconds"]))
                    if i + 1 < len(rows)
                    else 1200
                )
    frames[0].save(
        HERE / "replay.gif",
        save_all=True,
        append_images=frames[1:],
        duration=delays,
        loop=0,
        disposal=2,
    )


if __name__ == "__main__":
    build()
