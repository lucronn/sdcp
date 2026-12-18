"""Recognize the printed Cavebots Q generator offer when the short reader abstains."""

from PIL import Image, ImageChops

# Bitmaps from one separate March practice offer. Each limit is local to that
# piece of text so a matching long word cannot compensate for a wrong price.
GENERATOR_FIELDS = (
    (34, 72, 104, 0x3f00000000000c00007f00000000000e0000633e3e3e1e1e1f3e1f637f7f7f3f1f1f7f3f677fffff3f1f9e7fbf637ff3ff383f8c73b8637f73ff387f8c73b87f7e73fe387f8f7f383f3e63be387f8f3f301e1c001c001e071e00000000000000000000),  # Generator
    (130, 8, 9, 0x1c1c1c1c0c0c0c1e1e1c00),  # 1
    (145, 48, 40, 0x400000000000400000000010c0f1f1f00030e0f9fbf80070e0fbfffc00f060c39f1c01e060c39f1c03c0e0c3ff1c0380f081fb0803006000f000000000000000000),  # iron and slash
    (202, 8, 14, 0x3e7e707e7f7f637f3f1e00),  # 6
    (217, 32, 45, 0x60000000600001f8f9f1f3f8fbfbf3f8f3fff3f8639f91fc639f91fc7bff91f879fb11f038f0000000000),  # ston
    (249, 16, 20, 0x1f80bf80ff80ff80ff80ff00df000e000000),  # end of stone
)
Q_KEY = 0x7efecec6c6dedefe7e3000
W_KEY = 0xc6c6c6cededefefe7e0000
GENERATOR_INK = [255 if value >= 25 else 0 for value in range(256)]


def printed_generator(image, point):
    left, top = point[0] + 29, point[1] + 54
    right, bottom = left + 270, top + 15
    if left < 0 or top < 0 or right > image.width or bottom > image.height:
        return False
    gray = image.crop((left, top, right, bottom)).convert("L")
    upper = gray.crop((0, 0, gray.width, 1))
    lower = gray.crop((0, 14, gray.width, 15))
    paper = Image.blend(upper, lower, 0.5).resize(gray.size, Image.Resampling.NEAREST)
    ink = ImageChops.subtract(gray, paper).point(GENERATOR_INK).convert("1")

    def sample(column, width, dx, dy):
        x = column + dx
        return int.from_bytes(ink.crop((x, 1 + dy, x + width, 13 + dy)).tobytes(), "big")

    offsets = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    keys = [sample(11, 8, dx, dy) for dx, dy in offsets]
    q_error = min((key ^ Q_KEY).bit_count() for key in keys)
    w_error = min((key ^ W_KEY).bit_count() for key in keys)
    if q_error > 18 or q_error + 2 > w_error:
        return False
    return any(
        all((sample(x, width, dx, dy) ^ ref).bit_count() <= limit
            for x, width, limit, ref in GENERATOR_FIELDS)
        for dx, dy in offsets
    )
