"""Replay the installed counter reader on retained game pixels and original receipts."""
import gzip
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image

from cave_practice_digits import cave_number

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "cave-counter-reuse"
STUDY = HERE.parent / "cavebots" / "touching-digits"
sys.path.insert(0, str(PRIOR))
from review_events import public_reader, review

_, earlier = public_reader(PRIOR)
from decoder import cave_number as independently_qualified
from pixels import cave_ink


class PracticeRegions(earlier.Regions):
    @staticmethod
    def number_reader(hud, x, *, corrected=True):
        return cave_number(hud, x)


def read_gzip(path):
    with gzip.open(path, "rt") as stream:
        return json.load(stream)


def check_fields():
    counts = {}
    for arm in ("base", "split", "confirm", "digit"):
        folder = STUDY / arm
        frames = read_gzip(folder / "field-frames.json.gz")
        with ZipFile(folder / "field-masks.zip") as bank:
            masks = set()
            for name in bank.namelist():
                image = Image.frombytes("L", (80, 28), bank.read(name))
                assert cave_number(image, 0) == independently_qualified(image, 0)
                masks.add(int(name))
        assert all(len(row) == 4 and masks.issuperset(row[1:]) for row in frames)
        counts[arm] = 3 * len(frames)
    labels = json.loads((STUDY / "labels/labels.json").read_text())
    correct = unknown = 0
    for sample in labels:
        with Image.open(STUDY / "labels" / (sample["id"] + "-input.png")) as raw:
            seen = cave_number(cave_ink(raw), 0)
        assert seen == sample["new"]
        correct += seen == sample["printed"]
        unknown += seen is None
    holdout = STUDY.parent / "reconciliation/digit-check"
    holdout_labels = json.loads((holdout / "labels.json").read_text())
    holdout_correct = 0
    for sample in holdout_labels:
        with Image.open(holdout / f"{sample['id']:03}-read.png") as raw:
            seen = cave_number(cave_ink(raw), 0)
        assert seen == sample["corrected"]
        holdout_correct += seen == sample["label"]
    assert cave_number(Image.new("L", (80, 28)), 0) is None
    return dict(field_reads=counts, labeled=len(labels), correct=correct, unreadable=unknown,
                wrong=len(labels)-correct-unknown, linux_labels=len(holdout_labels),
                linux_correct=holdout_correct)


def check_originals():
    expected = json.loads((PRIOR / "full-results.json").read_text())
    games = {}
    for arm in ("base", "trial"):
        previous = read_gzip(PRIOR / "ten-minutes" / arm / "run.json.gz")
        rows = previous["episodes"][0]["turns"]
        actual = review(PRIOR, rows, region_class=PracticeRegions)
        assert actual == expected[arm]["readback"]
        recovered = [event["click"] for event in actual["additional_digs"]]
        assert recovered == [3816, 4428, 7548, 8256, 10356]
        build, = actual["additional_buildings"]
        assert (build["frame"], build["observed"], build["stone"], build["after"]) == (3952, 3960, 18, 13)
        games[arm] = dict(turns=len(rows), earlier_digs=actual["recorder_digs"],
                          verified_digs=actual["verified_digs"], earlier_buildings=actual["recorder_buildings"],
                          verified_buildings=actual["verified_buildings"], recovered_clicks=recovered,
                          smelter=build)
    return games


if __name__ == "__main__":
    print(json.dumps(dict(pixels=check_fields(), original_games=check_originals()), indent=2))
