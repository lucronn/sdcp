"""Encode the existing portable glyph sets without changing a mask or aspect ratio."""
import argparse
from base64 import b85encode
import json
from pathlib import Path
import sys
from zlib import compress

def packed(source):
    sys.path.insert(0,str(source.resolve()))
    from minefield import counter_alphabet
    forms = {k: [(format(bits,"x"), ratio) for bits,ratio in sorted(v)]
             for k,v in counter_alphabet().items()}
    raw = json.dumps(forms,sort_keys=True,separators=(",",":")).encode()
    return b85encode(compress(raw,9)).decode()

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_source",type=Path)
    print(packed(parser.parse_args().original_source))
