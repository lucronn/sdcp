"""Extract the two consecutive JPEGs that support one pictured score."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import counter
from panel import read


def witness(cache, folder, seconds, output):
    camera = read(folder / "pictures.json")
    keys = [key for packet in camera for _, key in packet["recent"]][:seconds * 20 - 4]
    if len(keys) != seconds * 20 - 4:
        raise ValueError("Missing pictures at the requested cutoff")

    def picture(frame):
        key = keys[frame - 1]
        if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
            raise ValueError("Invalid index")
        jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(jpeg).hexdigest() != key:
            raise ValueError(f"Picture mismatch at frame {frame}")
        return jpeg

    detect = counter.reader(cache / "bundle.js")
    scores = [detect(picture(i)) for i in range(1, len(keys) + 1)]
    card = counter.best(scores)
    print("Verified", card["points"], "from", card["source"], "through frame", len(keys))
    output.mkdir(parents=True)
    for tick in (card["frame"] - 1, card["frame"]):
        name = f"frame-{tick}.jpg"
        (output / name).write_bytes(picture(tick))
        print(name, tick / 20, scores[tick - 1], keys[tick - 1])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("seconds", type=int, choices=(10, 30, 60))
    parser.add_argument("output", type=Path)
    witness(**vars(parser.parse_args()))
