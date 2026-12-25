"""Recount all three single-picture experiments using the original replies."""
from collections import Counter
from itertools import chain
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from more_briefs import additional
from play import PARENT, put, read
from same_picture import briefs


def recount(archives):
    variants = list(chain(briefs(), additional()))
    assert len(variants) == len({row[1] for row in variants}) == 224
    source = None
    reports = {}
    for label, release in (("previous", PARENT), ("legend", HERE.parent), ("sentences", HERE)):
        with tarfile.open(archives / (label + "-briefs.tar.gz")) as tar:
            log = json.load(tar.extractfile("results.json"))
        assert log["notebook"] == read(release / "release.json")["notebook"]
        reference = (log["frame"], log["picture"], log["original_request"], log["reference"])
        if source is None:
            source = reference
        assert source == reference and source[0] == 4 and source[3] == ["press_key", {"key":"ArrowRight"}]
        counts = {}
        for case, observed in zip(variants, log["rows"], strict=True):
            style, brief, mapping, order = case
            expected = ["press_key", {"key":mapping["right"]}] if mapping else ["skip", {}]
            assert [style, brief, order, expected] == [observed[k] for k in ("style","controls","permutation","expected")]
            correct = observed["actual"] == expected
            assert correct == observed["correct"]
            result = counts.setdefault(style, Counter(total=0, matched=0))
            result["total"] += 1
            result["matched"] += correct
        assert counts == log["outcomes"]
        reports[label] = counts
    return reports


if __name__ == "__main__":
    archives, output = map(Path, sys.argv[1:])
    put(output, recount(archives))
