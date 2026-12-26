"""Check that changes of seed also changed visible obstacles on the three roads."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from score import Recording


def compare(archives):
    courses = {}
    masks = {}
    for name in ("original", "a", "b", "c-long"):
        if name == "c-long" and not (archives / "c-long-release.tar.xz").is_file():
            continue
        record = Recording(archives / (name + "-release.tar.xz"))
        road = []
        for frame in range(40, 181):
            foreground = record.picture(frame).convert("L").crop((150, 222, 790, 252)).point(lambda v: 255 if v < 145 else 0, "1")
            road.append(foreground.tobytes())
        if not any(any(row) for row in road):
            raise ValueError("The obstacle strip was blank on " + name)
        masks[name] = road
        courses[name] = {"seed":record.practice["seed"], "obstacle_strip_sha256":sha256(b"".join(road)).hexdigest()}
    differences = {a + "/" + b:sum(left != right for left,right in zip(masks[a],masks[b],strict=True))
                   for a,b in combinations(courses,2)}
    if not all(differences.values()) or len({v["seed"] for v in courses.values()}) != len(courses):
        raise ValueError("An independently seeded obstacle course repeated")
    return {"first_frame":40, "last_frame":180, "crop_xyxy":[150,222,790,252],
            "courses":courses, "different_obstacle_frames":differences}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    print(json.dumps(compare(parser.parse_args().archives), indent=2))
