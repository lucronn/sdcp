"""Draw two enlarged original crops from the diagnostic race."""
from PIL import Image, ImageDraw, ImageFont


def draw(agent, picture, destination):
    def font(size, bold=False):
        for candidate in (('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else
                           '/System/Library/Fonts/Supplemental/Arial.ttf'),
                          ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')):
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
        return ImageFont.load_default()

    canvas = Image.new('RGB', (784, 392), '#f8f6f1')
    pen = ImageDraw.Draw(canvas)
    pen.text((24, 17), 'Reading the car through a collision', font=font(30, True), fill='#192a33')
    for left, frame, title in ((24, 64, '3.2 s   /   Collision'), (408, 68, '3.4 s   /   Effect clears')):
        board = agent.track_image(picture(frame))
        colors = agent.race_colors(board)
        raw = agent.track_player(colors.car, colors.filled)
        x, y, fill = agent.racing_car_under_orange(colors, raw)
        crop = board.crop((x - 24, y - 16, x + 24, y + 16))
        canvas.paste(crop.resize((336, 224), Image.Resampling.NEAREST), (left, 60))
        pen.text((left, 293), title, font=font(21, True), fill='#192a33')
        pen.text((left, 327), f'Installed reading   {raw[2]:.0%}', font=font(19), fill='#34454c')
        pen.text((left, 353), f'Trial reading           {fill:.0%}', font=font(19, True), fill='#192a33')
    canvas.save(destination)
