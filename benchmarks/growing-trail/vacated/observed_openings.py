"""Read the two successive game poses behind each changed food route in the prior trial."""

from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
POCKETS = HERE.parent / "pockets"
sys.path.insert(0, str(POCKETS))
from verify_openings import board, contents, empty_region, neighbor

KEYS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")


class Pictures:
    def __init__(self, files, size):
        self.files, self.size = files, size
        self.timeline = {
            round(t * 20): k
            for packet in json.loads(files["pictures.json"])
            for t, k in packet["recent"]
        }
        self.read = cache(self._read)

    def _read(self, key):
        return board(self.files["pictures/" + key + ".jpg"], self.size)

    def pose(self, frame):
        return self.read(self.timeline[frame])

    def preceding(self, frame):
        cells, _ = self.pose(frame)
        i = frame - 1
        while i in self.timeline and self.pose(i)[0] == cells:
            i -= 1
        if i not in self.timeline:
            raise ValueError(f"No preceding pose before {frame}")
        return i, self.pose(i)[0]


def checked_opening(pictures, choice):
    frame = choice["frame"]
    cells, food = pictures.pose(frame)
    prior_frame, previous = pictures.preceding(frame)
    _, earlier = pictures.preceding(prior_frame)
    (prior_head,), (head,) = previous - earlier, cells - previous
    assert head in [neighbor(prior_head, d) for d in range(4)]
    emptied = previous - cells
    vacated = (
        next(iter(emptied))
        if len(emptied) == 1 and len(cells) == len(previous)
        else None
    )
    start = tuple(choice["start"])
    (heading,) = (d for d in range(4) if neighbor(head, d) == start)
    assert (
        list(food) == choice["food"] and pictures.timeline[frame] == choice["picture"]
    )
    options = {}
    occupied = cells | {start}
    for role, field in (("intended", "open_before"), ("selected", "open_after")):
        direction = KEYS.index(choice[role])
        region = empty_region(neighbor(start, direction), occupied)
        assert len(region) == choice[field]
        options[role] = dict(
            key=choice[role], space=len(region), includes_vacated=vacated in region
        )
    return dict(
        frame=frame,
        seconds=frame / 20,
        picture=choice["picture"],
        previous_frame=prior_frame,
        previous_picture=pictures.timeline[prior_frame],
        earlier_head=prior_head,
        head=head,
        committed=start,
        heading=heading,
        food=food,
        length=len(cells),
        vacated=vacated,
        options=options,
    )


def check():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    original = json.loads((POCKETS / "ten-route-checks.json").read_bytes())
    report = {}
    for name, history in original.items():
        files = contents(POCKETS / f"ten-{name}.tar.xz")
        served = json.loads(files["served.json"])["notebook"]
        assert served == history["notebook"] == protocol["previous_trial"]
        pictures = Pictures(files, protocol["settings"][name]["viewport"])
        report[name] = [
            checked_opening(pictures, choice) for choice in history["changes"]
        ]
    return report


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
