"""Compare the counter readers on all distinct archived inputs, with interleaved run order."""
import json
import random
from statistics import median
from time import thread_time_ns
from zipfile import ZipFile

from PIL import Image
from optics import STUDY, baseline, read_number
from functools import partial


def summarize(rounds, fields):
    per_field = {stage: round(median(r[stage] for r in rounds) / fields / 1000, 2)
                 for stage in ("base", "trial")}
    paired = median(r["trial"] - r["base"] for r in rounds) / fields / 1000
    return per_field, round(paired, 2)


def compare():
    fields = set()
    for name in ("base", "split", "confirm", "digit"):
        with ZipFile(STUDY / name / "field-masks.zip") as inputs:
            fields.update(inputs.read(key) for key in inputs.namelist())
    images = [Image.frombytes("L", (80, 28), data) for data in sorted(fields)]
    readers = (partial(baseline, corrected=False), read_number)
    expected = [[f(im, 0) for im in images] for f in readers]
    rounds = []
    for i in range(14):
        order = list(range(len(images)))
        random.Random(i).shuffle(order)
        measurements = {}
        for k in ((0, 1) if i % 2 == 0 else (1, 0)):
            reader = readers[k]
            start = thread_time_ns()
            values = [reader(images[n], 0) for n in order]
            measurements[("base", "trial")[k]] = thread_time_ns() - start
            assert values == [expected[k][n] for n in order]
        rounds.append(measurements)
    times, difference = summarize(rounds, len(images))
    return dict(fields=len(images), median_us_per_field=times, median_paired_change_us_per_field=difference)


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
