"""Exercise the new scorer on original Mac/Linux photographs and unlike symbols."""

from io import BytesIO
from itertools import combinations, product
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from moving_prints import moving_icons

HERE = Path(__file__).resolve().parent
CARDS = HERE.parent
sys.path.insert(0, str(CARDS / "first-reveal"))
from audit import assemble, read
from align_faces import aligned_icons
from pictured_matches import centered_face, score


def common_paper(crop):
    mask = crop.min(axis=2) > 220
    return np.where(mask[:, :, None], [250, 250, 250], [39, 102, 159]).astype(np.int16)


def check():
    prior = CARDS / "first-reveal/known-choice"
    observations = read(prior / "uncredited-prints.json")
    games = read(prior / "results.json")["games"]
    linux = CARDS / "linux-release"
    bus = read(linux / "bus-evidence.json")["mac_match"]
    prints, controls, recovered = [], [], {}
    for board, source, name, base in (
        ("c", prior, "trial-c", "parent-c"),
        ("d", prior, "trial-d", "parent-d"),
        ("linux", linux, "trial-fresh", "parent-fresh"),
    ):
        with TemporaryDirectory() as tmp:
            full = Path(tmp) / "game.tar"
            _, packets = assemble(source / name, source / base / "capture.tar.gz", full)
            clock = {round(t * 20): key for p in packets for t, key in p["recent"]}
            missed = (
                [(bus["cells"], bus["both_faces"])]
                if board == "linux"
                else [
                    (e["cells"], round(e["faces_s"] * 20))
                    for e in observations
                    if e["shuffle"] == board
                ]
            )
            result = score(
                full, native_faces=True, center_native=True, icons=moving_icons
            )
            matches = {tuple(m["cells"]) for m in result["matches"]}
            assert all(tuple(cells) in matches for cells, _ in missed)
            recovered[board] = [list(cells) for cells, _ in missed]
            with tarfile.open(full) as bundle:

                def crop(tick, cell):
                    data = bundle.extractfile("pictures/" + clock[tick] + ".jpg").read()
                    with Image.open(BytesIO(data)) as image:
                        return centered_face(image.convert("RGB"), cell, native=True)

                for cells, exposed in missed:
                    for tick in (exposed, exposed + 1):
                        pair = [crop(tick, i) for i in cells]
                        assert not aligned_icons(*pair, True)
                        assert moving_icons(*pair, True)
                if board == "c":
                    known = games[name]["matches"]
                    examples = missed + [(m["cells"], m["both_faces"]) for m in known]
                    assert sorted(i for cells, _ in examples for i in cells) == list(
                        range(10)
                    )
                    prints = [
                        [crop(tick, i) for i in cells] for cells, tick in examples
                    ]
                    back_tick = known[0]["click_frames"][0]
                    empty_tick = known[0]["both_vacant"]
                    controls = [
                        crop(tick, known[0]["cells"][0])
                        for tick in (back_tick, empty_tick)
                    ]

    rejected = {"original": 0, "same_paper": 0, "covered_or_blank": 0}
    for first, second in combinations(prints, 2):
        for a, b in product(first, second):
            for left, right in ((a, b), (b, a)):
                assert not moving_icons(left, right, True)
                rejected["original"] += 1
                assert not moving_icons(common_paper(left), common_paper(right), True)
                rejected["same_paper"] += 1
    same_paper_matches = 0
    for pair in prints:
        for first, second in (pair, pair[::-1]):
            assert moving_icons(common_paper(first), common_paper(second), True)
            same_paper_matches += 1
        for face, control in product(pair, controls):
            for left, right in ((face, control), (control, face)):
                assert not moving_icons(left, right, True)
                rejected["covered_or_blank"] += 1
    return {"recovered": recovered, "rejected": rejected, "same_paper_matches": same_paper_matches}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
