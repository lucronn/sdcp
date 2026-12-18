"""Check a second, tighter original HUD crop when the first OCR crop was unread."""
from hashlib import sha256
from pathlib import Path
import json
from PIL import Image


def digits(words):
    return [w['text'].strip() for w in words if w['text'].strip().isdigit()]


def tighter(image):
    return image.crop((68,65,160,126)).resize((276,183),Image.Resampling.LANCZOS)


def confirm(folder,item):
    readings=json.loads((folder/'hud-reread.json').read_text())
    result=next(r for r in readings if r['frame']==item['frame'])
    assert not digits(item['words']) and result['hash']==item['hash']
    with Image.open(folder/'pictures'/(item['hash']+'.jpg')) as src:
        assert sha256(tighter(src).tobytes()).hexdigest()==result['crop_sha256']
    return digits(result['words'])==[str(item['optical_hud'])]
