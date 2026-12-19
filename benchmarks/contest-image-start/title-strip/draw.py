"""Draw both real game pictures and the measured cost of reaching the first road turn."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from verify import track_image

HERE = Path(__file__).resolve().parent


def render(results, destination):
    hosts = results["hosts"]
    name = next(h for h in ("linux", "mac") if hosts[h]["identical_transitions"])
    host = hosts[name]
    pair = next(
        p["pair"] for p in host["pairs"] if p["same_opening_through_first_road"]
    )
    run = host["series"]["trial"][pair - 1]
    opening = run["observations"]
    page = Image.new("RGB", (1032, 750), "#f7f4eb")
    ink, slate, accent = "#15252a", "#43565b", "#126c61"
    draw = ImageDraw.Draw(page)

    def label(x, y, value, size=21, color=ink):
        draw.text((x, y), value, font=ImageFont.load_default(size=size), fill=color)

    label(34, 20, "Press Space, then read the road", 38)
    label(
        36,
        76,
        "Off Line  /  original organizer pictures  /  first matched "
        + name.title()
        + " pair",
        19,
        slate,
    )
    for j, shot in enumerate((opening[0], opening[-1])):
        photo = HERE / name / "pictures" / (shot["image"] + ".jpg")
        road = track_image(photo.read_bytes())
        assert road.size == (256, 256)
        if not j:
            ImageDraw.Draw(road).rectangle((29, 7, 226, 50), outline="#dc322f", width=2)
        x = 35 + 320 * j
        page.paste(road, (x, 151))
        label(
            x,
            115,
            ("Title" if j == 0 else "First road picture")
            + f"  /  frame {shot['frame']}",
            20,
        )
        label(x, 418, f"{shot['blue_pixels']:,} blue pixels in strip", 17, slate)
    label(672, 160, "The start rule", 23, accent)
    label(672, 210, "Count blue lettering in the", 21)
    label(672, 242, "outlined strip. Press Space", 21)
    label(672, 274, "if the count exceeds 500.", 21)
    label(672, 335, "8,232 pixels in the strip", 19, slate)
    label(672, 367, "65,536 on the whole road", 19, slate)
    draw.line((35, 463, 997, 463), fill="#b9c0ba")
    label(35, 480, "Median player CPU, milliseconds", 24)
    label(35, 516, "Installed to trial", 18, slate)
    for x, s in (
        (221, "First Space"),
        (442, "First road"),
        (681, "Through first road"),
    ):
        label(x, 516, s, 18, slate)
    for i, h in enumerate(("mac", "linux")):
        study = hosts[h]
        fixed = study["matched_medians_ms"]
        first = study["paired_first_turn"]
        y = 553 + 44 * i
        label(35, y, h.title(), 23)
        for x, data in (
            (
                221,
                [
                    first[r]["first_median_ms"]["thread_cpu_ms"]
                    for r in ("parent", "trial")
                ],
            ),
            (442, [fixed[r]["road_cpu_ms"] for r in ("parent", "trial")]),
            (681, [fixed[r]["opening_cpu_ms"] for r in ("parent", "trial")]),
        ):
            label(
                x,
                y,
                "  to  ".join("n/a" if n is None else f"{n:.1f}" for n in data),
                23,
                accent,
            )
    first_reply = {
        h: [
            hosts[h]["paired_first_turn"][r]["first_median_ms"]["relay_ms"]
            for r in ("parent", "trial")
        ]
        for h in ("mac", "linux")
    }
    label(35, 650, "First reply elapsed", 20)
    for x, h, title in ((221, "mac", "Mac"), (575, "linux", "Linux")):
        before, after = first_reply[h]
        label(x, 650, f"{title}   {before:.1f} to {after:.1f} ms", 21, accent)
    label(
        35,
        714,
        "First Space uses all four starts per notebook and host. Other columns use matching picture sequences.",
        16,
        slate,
    )
    page.save(destination)


if __name__ == "__main__":
    render(json.loads(Path(sys.argv[1]).read_bytes()), Path(sys.argv[2]))
