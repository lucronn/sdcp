# Fallback for a scheduled site inspection whose short recipe was unreadable.
# The trailing blank prevents a longer price/unit from matching the line prefix.
CAVE_GENERATOR_TEXT = "[Q] Generator - 1 iron / 6 stone "


def cave_generator_tones(image, point):
    import numpy as np
    x, y = point
    if not (0 <= x + 28 and x + 298 <= image.width and 0 <= y + 53 and y + 69 <= image.height):
        return None
    parts = [np.asarray(image.crop((x + left, y + 53, x + right, y + 69)), dtype=np.int16)
             for left, right in ((28, 159), (159, 298))]
    rgb = np.concatenate(parts, axis=1)
    cyan = np.minimum(rgb[:, :, 1], rgb[:, :, 2])
    background = np.minimum(cyan[:2].mean(axis=0), cyan[-2:].mean(axis=0))
    return np.clip(cyan - background, 0, 255).astype(np.float32)


@lru_cache(maxsize=1)
def cave_generator_reference():
    import numpy as np
    packed = zlib.decompress(base64.b64decode(GENERATOR_REFERENCE_DATA))
    glyphs = np.frombuffer(packed, dtype=np.uint8).reshape(len(CAVE_GENERATOR_TEXT), 12, 8).astype(np.float32)
    printed = np.array([c != " " for c in CAVE_GENERATOR_TEXT])
    prices_and_key = np.array([c in "Q16" for c in CAVE_GENERATOR_TEXT])
    centered = glyphs - glyphs.mean(axis=(1, 2), keepdims=True)
    norm = np.sqrt((centered * centered).sum(axis=(1, 2)))
    return centered / np.maximum(norm[:, None, None], 1), printed, prices_and_key


def cave_printed_generator(image, point):
    import numpy as np
    tones = cave_generator_tones(image, point)
    if tones is None:
        return False
    count = len(CAVE_GENERATOR_TEXT)
    windows = np.lib.stride_tricks.sliding_window_view(tones, (12, 8 * count))
    # A single translation must fit the key, name and price in their printed order.
    glyphs = windows.reshape(*windows.shape[:2], 12, count, 8).transpose(0, 1, 3, 2, 4)
    centered = glyphs - glyphs.mean(axis=(3, 4), keepdims=True)
    norms = np.sqrt(np.einsum("ijchw,ijchw->ijc", centered, centered))
    reference, printed, critical = cave_generator_reference()
    scores = np.einsum("ijchw,chw->ijc", centered, reference) / np.maximum(norms, 1)
    averages = scores[:, :, printed].mean(axis=2)
    y, x = np.unravel_index(averages.argmax(), averages.shape)
    quality = scores[y, x]
    contrast = norms[y, x] / (12 * 8) ** .5
    return bool(averages[y, x] >= .91 and quality[printed].min() >= .8
                and quality[critical].min() >= .89 and contrast[printed].min() >= 14
                and contrast[~printed].max() <= 14)
