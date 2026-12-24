"""Illustrate the real car pixels the released reader used on the two live hosts."""

from hashlib import sha256
from PIL import Image, ImageDraw, ImageChops

from corner_replay import PANELS, canvas, text, INK, GREEN, MUTED


def render(exchange, linux, mac, destination, write):
    import agent

    data = exchange["car_fill_test"]
    box = data["health_rectangle_xyxy"]
    points = data["changed_health_pixels"]
    img, d = canvas(
        "Eleven pixels changed the turn",
        "The same driver saw the same road at 19.80 s. Both copies had made the same 98 moves.",
    )
    for x, host, folder in zip(PANELS, ("ubuntu", "mac"), (linux, mac)):
        row = exchange["pictures"][host]
        raw = (folder / "pictures" / (row["image"] + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == row["image"]
        panel = agent.track_image(raw).convert("RGB")
        name = "Ubuntu" if host == "ubuntu" else "Mac"
        text(d, x, 156, name, 31, INK, True)
        cx, cy = row["car"][:2]
        bounds = (cx - 14, cy - 14, cx + 14, cy + 14)
        scale = 10
        zoom = panel.crop(bounds).resize(
            (28 * scale, 28 * scale), Image.Resampling.NEAREST
        )
        overlay = ImageDraw.Draw(zoom)
        lo, top = bounds[:2]

        def outline(a, b, c, e, color, width):
            overlay.rectangle(
                (
                    (a - lo) * scale,
                    (b - top) * scale,
                    (c - lo) * scale - 1,
                    (e - top) * scale - 1,
                ),
                outline=color,
                width=width,
            )

        outline(*box, "#ffffff", 2)
        outline(
            min(p[0] for p in points),
            min(p[1] for p in points),
            max(p[0] for p in points) + 1,
            max(p[1] for p in points) + 1,
            "#ffdd44",
            2,
        )
        img.paste(zoom, (x, 210))
        colors = agent.race_colors(panel)
        mask = (
            colors.filled.crop(box)
            .resize((110, 130), Image.Resampling.NEAREST)
            .convert("RGB")
        )
        img.paste(mask, (x + 307, 224))
        text(d, x + 307, 372, "Fill mask", 19, MUTED)
        count = data["classified_fill_pixels"][host]
        text(
            d,
            x,
            522,
            f"{count} of {data['area_pixels']} pixels read as filled",
            25,
            INK,
            True,
        )
        reply = exchange["actions"][host]["own"]
        steps = reply[1]["steps"]
        key = steps[0]["keys"][0].removeprefix("Arrow")
        text(
            d,
            x,
            573,
            f"{key} for {steps[0]['duration_frames'] * 50} ms",
            31,
            GREEN,
            True,
        )
    text(
        d,
        44,
        652,
        "Swapping only the yellow row reversed both decisions in replay.",
        24,
        MUTED,
    )
    if write:
        img.save(destination)
    else:
        retained = Image.open(destination).convert("RGB")
        for x in PANELS:
            for region in ((x, 210, x + 280, 490), (x + 307, 224, x + 417, 354)):
                if ImageChops.difference(
                    img.crop(region), retained.crop(region)
                ).getbbox():
                    raise ValueError("The illustrated camera comparison differs")
