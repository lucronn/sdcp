"""Read the two normal camera JPEGs with each historical counter after the native games finish."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def read(source, folder):
    sys.path.insert(0, str(source))
    import numpy as np
    from PIL import Image
    from minefield import flag_balance, opening_grid

    first = np.asarray(Image.open(folder / "opening.jpg").convert("L"), dtype=np.int16)
    grid = opening_grid(first)
    assert grid is not None
    last = np.asarray(Image.open(folder / "finish.jpg").convert("L"), dtype=np.int16)
    return {"reader_sha256": sha256((source/"minefield.py").read_bytes()).hexdigest(),
            "opening": flag_balance(first, grid), "finish": flag_balance(last, grid)}


def record(root):
    with TemporaryDirectory() as tmp:
        old = Path(tmp)
        shutil.copyfile(root/"staged/source/minefield.py", old/"minefield.py")
        subprocess.run(["patch", "-p1", "-i", HERE/"first-linux/reader.patch"], cwd=old, check=True)
        sources = {"system_fonts": old, "bundled_font": root/"trial-source"}
        for folder in (root/"captures").glob("*/*"):
            if not (folder/"finish.jpg").is_file():
                continue
            results = {}
            for label, source in sources.items():
                data = subprocess.check_output([sys.executable, __file__, "--source", source, folder])
                results[label] = json.loads(data)
            (folder/"font-witness.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--source", type=Path)
    args=cli.parse_args()
    if args.source:
        print(json.dumps(read(args.source.resolve(), args.folder)))
    else:
        record(args.folder.resolve())
