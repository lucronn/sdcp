"""Draw eight seeds from the frozen notebook digest and reject previously registered seeds."""

import json
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent


def draw():
    ids = json.loads((HERE / "builds.json").read_bytes())
    digest = ids["camera-target"]["notebook"]
    historical = set()

    def collect(value):
        if type(value) is int:
            historical.add(value)
        if isinstance(value, dict):
            for item in value.values():
                collect(item)
        if isinstance(value, list):
            for item in value:
                collect(item)

    for path in HERE.parent.glob("*/courses.json"):
        collect(json.loads(path.read_bytes()))
    rng = Random(int(digest, 16))
    selected = {}
    while len(selected) < 8:
        seed = rng.randrange(100000, 1000000)
        if seed not in historical and seed not in selected.values():
            selected["held" + str(len(selected) + 1)] = seed
    return selected


if __name__ == "__main__":
    print(json.dumps(draw(), indent=2))
