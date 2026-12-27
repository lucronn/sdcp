"""Use one paid reference photo to build normal and failure-reproduction contestants."""
from hashlib import sha256
import base64
import json
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent
PARENTS = {
    "scheduled": "38bd2dd1ec579552e253c097ece3b477adfe816e8b9835914aec952f66dd7f3f",
    "later": "da00caf03c26d94e5d2b705bb925fee2d9ebe9734b970c2239c1bda416bc401d",
}
PHOTO = "b73d25d98e60f11f079dd46c5a8bebf579bc6f45e97878c8589c0761769d84bf"


def build(source, photo, parent, group, output):
    import numpy as np
    sys.path.insert(0, str(source))
    from functools import lru_cache
    from agent import cave_image
    assert sha256(photo.read_bytes()).hexdigest() == PHOTO
    original = parent.read_bytes()
    assert sha256(original).hexdigest() == PARENTS[group]
    reader = (HERE / "reader.py").read_text()
    namespace = {"lru_cache": lru_cache}
    exec(reader, namespace)
    width = 8 * len(namespace["CAVE_GENERATOR_TEXT"])
    tones = namespace["cave_generator_tones"](cave_image(photo.read_bytes(), bands=True), (428, 252))
    glyphs = tones[1:13, 3:3+width].reshape(12,-1,8).transpose(1,0,2)
    # Four-bit quantization keeps the existing notebook's single-file format compact.
    data = (np.rint(glyphs / 16) * 16).clip(0,255).astype(np.uint8).tobytes()
    constant = base64.b64encode(zlib.compress(data,9)).decode()
    book = json.loads(original)
    cell, = [c for c in book["cells"] if c["id"]=="agent"]
    script = "".join(cell["source"])
    anchor = "class CaveManager:"
    assert script.count(anchor)==1
    script = script.replace(anchor, f'GENERATOR_REFERENCE_DATA = "{constant}"\n\n\n'+reader+"\n\n"+anchor)
    old = '                recipe = cave_tooltip(image, hover, (64, 56), CAVE_RECIPES)\n'
    assert script.count(old)==1
    script = script.replace(old, old + '                if recipe is None and iron >= 1 and stone >= 6 and cave_printed_generator(image, hover):\n                    recipe = "power"\n')
    assert script.startswith("%%writefile agent.py\n")
    compile(script.partition("\n")[2], "agent.py", "exec")
    cell["source"] = script.splitlines(keepends=True)
    encoded = (json.dumps(book, ensure_ascii=False, indent=1)+"\n").encode()
    output.mkdir(parents=True, exist_ok=True)
    (output / "sdcp-contest.ipynb").write_bytes(encoded)
    (output / "agent.py").write_text(script.partition("\n")[2])
    return dict(parent=PARENTS[group], notebook=sha256(encoded).hexdigest(), reference=PHOTO,
                agent=sha256((output / "agent.py").read_bytes()).hexdigest())


if __name__=="__main__":
    src,photo,parent=map(lambda x:Path(x).resolve(),sys.argv[1:4])
    print(json.dumps(build(src,photo,parent,sys.argv[4],Path(sys.argv[5]).resolve()),indent=2))
