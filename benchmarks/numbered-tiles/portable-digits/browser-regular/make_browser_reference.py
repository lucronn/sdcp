"""Add the digit subset, using the exact Debian browser reference and its font license."""
import base64
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import zlib
from fontTools import subset
from fontTools.ttLib import TTFont

ORIGINAL = 'bade59d822652f76e6941aa87b40a87c13d1cc70db98ededb5011127efafd1d3'
NAME = 'LiberationSans-Regular.ttf'

def generate(original_module, fonts, output):
    data = (fonts / NAME).read_bytes()
    assert sha256(data).hexdigest() == ORIGINAL
    font = TTFont(BytesIO(data), recalcTimestamp=False)
    options = subset.Options()
    options.layout_features = ['kern']
    options.legacy_kern = True
    options.name_IDs = [0, 1, 2, 3, 4, 6, 13, 14]
    narrow = subset.Subsetter(options=options)
    narrow.populate(unicodes=range(48, 58))
    narrow.subset(font)
    names = {1:'SDCP Numeric Reference', 2:'Regular', 3:'SDCPNumericReference-Regular',
             4:'SDCP Numeric Reference Regular', 6:'SDCPNumericReference-Regular'}
    for record in font['name'].names:
        if record.nameID in names:
            record.string = names[record.nameID].encode(record.getEncoding())
    assert set(font.getBestCmap()) == set(range(48,58))
    pocket = BytesIO()
    font.save(pocket)
    payload = base64.b85encode(zlib.compress(pocket.getvalue(), 9)).decode()
    rights = (fonts/'copyright').read_text().split('Files: *\n',1)[1].split('\nFiles: debian/',1)[0].strip()
    rights = '\n'.join('' if s.strip()=='.' else s.strip() for s in rights.splitlines())
    rights = '\n\n'.join(' '.join(group.split()) for group in rights.split('\n\n') if group.strip())
    module = original_module.read_text()
    marker='@lru_cache(maxsize=2)'
    assert module.count(marker) == 1
    addition = 'BROWSER_DIGITS_LICENSE = """'+rights+'\n"""\n\n'
    addition += 'SUBSETS['+repr(NAME)+'] = (\n'
    addition += ''.join('    '+repr(payload[i:i+240])+'\n' for i in range(0,len(payload),240))
    addition += ')\n\n\n@lru_cache(maxsize=3)'
    output.write_text(module.replace(marker,addition))

if __name__=='__main__':
    generate(*map(Path, sys.argv[1:]))
