"""Make the purchase comparison from the original organizer JPEGs."""
import json

from PIL import Image, ImageDraw, ImageFont

from check import HERE, original


def font(size):
    for path in ('DejaVuSans.ttf', '/System/Library/Fonts/Supplemental/Arial.ttf'):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(data):
    event = data['first_purchase']
    canvas = Image.new('RGB', (860, 494), '#17191d')
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 20), 'Cavebots  /  Buying a smelter', font=font(28), fill='white')
    draw.text((24, 61), 'Price in the game    3 energy    2 iron    5 stone',
              font=font(18), fill='#b7c4d4')
    x, y = event['point']
    for i, (title, entry) in enumerate([('First visit', event['previous_offer']),
                                         ('Returned and pressed Q', event['purchase_offer']),
                                         ('Payment appeared', event['payment'])]):
        image, balances = original({'image_sha256': entry['image']})
        assert balances == entry['balances']
        top = 104 + 126 * i
        draw.line((24, top, 836, top), fill='#505864')
        draw.text((24, top + 10), f"{entry['seconds']:.1f} s   {title}", font=font(21), fill='white')
        source = image.crop((x + 2, y + 22, x + 382, y + 77))
        canvas.paste(source, (24, top + 47))
        draw.text((427, top + 55), f'{balances[0]} energy      {balances[1]} iron      {balances[2]} stone',
                  font=font(21), fill='#d3e2df')
    canvas.save(HERE / 'purchase.png')


if __name__ == '__main__':
    render(json.loads((HERE / 'results.json').read_bytes()))
