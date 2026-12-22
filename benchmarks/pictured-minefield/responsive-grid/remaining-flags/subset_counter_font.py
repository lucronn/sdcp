"""Rebuild the neutral counter alphabet from the same openly licensed DejaVu Sans Mono."""
from base64 import b85encode
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zlib import compress

from fontTools import subset
from fontTools.ttLib import TTFont

SOURCE = "602ec86b8948cfcd956482fe64f94c36c867770149ef2f791d4613f443bcecb3"


def subset_data(source):
    data = source.read_bytes()
    if sha256(data).hexdigest() != SOURCE:
        raise ValueError("The supplied DejaVu Sans Mono font differs from the reference")
    font = TTFont(BytesIO(data), recalcTimestamp=False)
    options = subset.Options()
    selector = subset.Subsetter(options=options)
    selector.populate(text="Flags left:0123456789")
    selector.subset(font)
    output = BytesIO()
    font.save(output)
    return b85encode(compress(output.getvalue(), 9)).decode()


if __name__ == "__main__":
    print(subset_data(Path(sys.argv[1])))
