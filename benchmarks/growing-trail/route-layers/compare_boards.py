"""Compare the actual installed search functions on enumerated and generated boards."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from random import Random
import sys


def module(source, name):
    spec = importlib.util.spec_from_file_location(name, source)
    imported = importlib.util.module_from_spec(spec)
    sys.modules[name] = imported
    spec.loader.exec_module(imported)
    return imported


def compare(previous, candidate):
    old = module(previous, "old_trail").route
    new = module(candidate, "new_trail").route
    small = [(x, y) for y in range(3) for x in range(3)]
    counts = {"exhaustive": 0, "rectangles": 0}
    def check(key, *args):
        expected, actual = old(*args), new(*args)
        if expected != actual:
            raise AssertionError((args, expected, actual))
        counts[key] += 1
    for mask in range(1 << len(small)):
        body = {cell for i, cell in enumerate(small) if mask & 1 << i}
        for head in body:
            for food in small:
                for heading in range(4):
                    for wrap in (False, True):
                        check("exhaustive", head, heading, body, food, (3, 3), wrap)
    random = Random(736285)
    for width, height in ((1, 9), (12, 1), (4, 7), (10, 6), (19, 24), (128, 4)):
        cells = [(x, y) for x in range(width) for y in range(height)]
        for _ in range(100):
            head, food = random.choice(cells), random.choice(cells)
            body = set(random.sample(cells, random.randrange(len(cells))))
            for wrap in (False, True):
                for heading in range(4):
                    check("rectangles", head, heading, body, food, (width, height), wrap)
    return dict(counts=counts, previous=sha256(previous.read_bytes()).hexdigest(),
                candidate=sha256(candidate.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("previous", "candidate", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    result = compare(args.previous, args.candidate)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
