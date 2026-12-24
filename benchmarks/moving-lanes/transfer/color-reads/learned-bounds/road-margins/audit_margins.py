"""Recompute the scalar margin for every native frontier on an original camera."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "multiple-frogs"))
from replay import replay


def measure(source, kit, camera):
    sys.path[:0] = [str(source), str(source / "tests"), str(kit)]
    import moving_lanes as lanes
    from test_road_margins import scalar
    assert lanes.road_margin_reader() is not None
    init, read = lanes.RoadMargins.__init__, lanes.RoadMargins.read
    counts = {"boards":0, "frontiers":0, "positions":0, "margins":0}

    def remember(self, native, observed):
        init(self, native, observed)
        self.observed = observed
        counts["boards"] += 1

    def compare(self, frontier, origin, pitch, times):
        result = read(self, frontier, origin, pitch, times)
        if frontier:
            expected = scalar(self.observed, frontier, origin, pitch, times)
            assert result == expected
            counts["frontiers"] += 1
            counts["positions"] += len(expected)
            counts["margins"] += 5 * len(expected)
        return result

    lanes.RoadMargins.__init__, lanes.RoadMargins.read = remember, compare
    verdict = replay(source, kit, camera)
    assert verdict["turns"] == verdict["matching"] == 449 and counts["margins"] > 0
    return {**counts, **verdict}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source","kit","camera"):
        parser.add_argument(field,type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.source.resolve(),args.kit.resolve(),args.camera.resolve()),indent=2))
