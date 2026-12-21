"""Compare the packaged subset with the original face using FreeType at every registered size."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from PIL import ImageFont

def measure(root, full):
    sys.path.insert(0,str(root/'candidate'))
    from numbered_tile_fonts import BROWSER_DIGITS_LICENSE, digit_font
    assert sha256(full.read_bytes()).hexdigest()=='bade59d822652f76e6941aa87b40a87c13d1cc70db98ededb5011127efafd1d3'
    assert 'SIL OPEN FONT LICENSE' in BROWSER_DIGITS_LICENSE
    rows=[]
    for size in [12,14,16,18,22,40]:
        old=ImageFont.truetype(BytesIO(full.read_bytes()),size)
        new=digit_font('LiberationSans-Regular.ttf',size)
        assert new.getname()==('SDCP Numeric Reference','Regular')
        for label in map(str,range(1,16)):
            def shape(f):
                ink=f.getmask(label,'L')
                return [list(ink.size),list(f.getbbox(label)),f.getlength(label),sha256(bytes(ink)).hexdigest()]
            expected=shape(old)
            assert shape(new)==expected,(size,label)
            rows.append(dict(size=size,label=label,matched=expected))
    return dict(source=sha256(full.read_bytes()).hexdigest(),matches=len(rows),rows=rows)

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    (root/'glyphs.json').write_text(json.dumps(measure(root,Path(sys.argv[1])),indent=2)+'\n')
