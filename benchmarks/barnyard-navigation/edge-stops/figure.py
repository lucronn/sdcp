"""Show the original game crops for the first 24-pixel trial at their measured intervals."""

from io import BytesIO
import tarfile

from PIL import Image, ImageDraw, ImageFont

from check import HERE, check


def render():
    panels = []
    durations = []
    heading = ImageFont.load_default(size=24)
    label = ImageFont.load_default(size=18)
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        trial = check(archive)["route-revisit"]
        rows = trial["samples"]
        target = 24
        start = rows[1]["x"]
        for i, row in enumerate(rows):
            panel = Image.new("RGB", (540, 440), "#192027")
            draw = ImageDraw.Draw(panel)
            draw.text(
                (20, 10), "Magadeath  /  Stop at 24 pixels", font=heading, fill="white"
            )
            action = {"KeyA": "Step left", "KeyD": "Step right", None: "Keys released"}[
                row["key"]
            ]
            draw.text(
                (20, 49),
                f"{max(0, row['seconds']):.2f} s    {action}",
                font=label,
                fill="#d9e0e3",
            )
            data = archive.extractfile("evidence/" + row["file"]).read()
            with Image.open(BytesIO(data)) as picture:
                panel.paste(
                    picture.resize((500, 320), Image.Resampling.NEAREST), (20, 79)
                )
            for x, colour, y in (
                (start + target, "#80e7de", 368),
                (row["x"], "#ffc165", 385),
            ):
                at = 20 + 2 * x
                draw.line((at, y, at, y + 12), fill=colour, width=4)
            draw.text((20, 409), "Goal  +24 px", font=label, fill="#80e7de")
            draw.text(
                (223, 409),
                f"Crate edge  {row['offset']:+d} px",
                font=label,
                fill="#ffc165",
            )
            panels.append(panel)
            durations.append(
                round((rows[i + 1]["seconds"] - row["seconds"]) * 1000)
                if i + 1 < len(rows)
                else 1600
            )
    panels[0].save(
        HERE / "replay.gif",
        save_all=True,
        append_images=panels[1:],
        duration=durations,
        loop=0,
        disposal=2,
    )


if __name__ == "__main__":
    render()
