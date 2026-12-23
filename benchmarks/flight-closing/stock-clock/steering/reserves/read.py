"""Read the stock game's reserve icons from its already decoded 200-pixel-wide picture."""

SLOTS = tuple(round((24 + index * 200 / 3) / 8) for index in range(8))


def pictured_reserves(image):
    if image.mode != "RGB" or image.width != 200 or image.height < 4:
        return None
    pixels = image.load()
    # The upper and lower strokes of the printed dollar sign identify a live HUD.
    if min(pixels[73, 2]) < 150 or min(pixels[73, 3]) < 150 or min(pixels[74, 3]) < 170:
        return None
    count = 0
    empty = False
    for x in SLOTS:
        green_peak = -255
        light_peak = 0
        for column in (x - 1, x, x + 1):
            for y in (2, 3):
                r, g, b = pixels[column, y]
                green_peak = max(green_peak, min(g - r, g - b))
                light_peak = max(light_peak, min(r, g, b))
        if green_peak <= 4:
            empty = True
        elif green_peak >= 18 and light_peak >= 110 and not empty:
            count += 1
        else:
            return None
    return count
