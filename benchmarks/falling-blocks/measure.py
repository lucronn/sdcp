"""Reconcile the organizer receipts and count visible changes to the falling-block pile."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "growing-trail"))
from measure_trail import contents, measure_run


def board(jpeg, size):
    with Image.open(BytesIO(jpeg)) as im:
        assert im.size == tuple(size)
        pixels = np.asarray(im.convert("RGB"), dtype=np.int16)
    x, y = (size[0] - 320) // 2, (size[1] - 640) // 2
    assert (pixels[y - 1, x : x + 320].min(axis=1) > 145).mean() > 0.98
    assert (pixels[y : y + 640, x - 1].min(axis=1) > 145).mean() > 0.98
    centers = pixels[y + 16 : y + 640 : 32, x + 16 : x + 320 : 32]
    occupied = np.ptp(centers, axis=2) > 65
    cells = frozenset(map(tuple, np.argwhere(occupied).tolist()))
    letters = pixels[y + 298 : y + 342, x + 32 : x + 288]
    banner = ((letters.min(axis=2) > 175) & (np.ptp(letters, axis=2) < 26)).sum()
    return cells, bool(banner > 200)


def split_clear(landing, pile, after):
    """Count completed rows when the game hides the landing for one picture."""
    if not pile < landing or len(landing) - len(pile) != 4:
        return 0
    full = [r for r, n in Counter(r for r, _ in landing).items() if n == 10]
    if not full or any(all((row, c) in pile for c in range(10)) for row in full):
        return 0
    remains = {(r + sum(row > r for row in full), c) for r, c in landing if r not in full}
    entering = after - remains
    if not remains <= after or len(entering) > 4 or any(r >= 4 for r, _ in entering):
        return 0
    return len(full)


def count_pile(timeline, picture, viewport):
    cache = {}
    confirmed, clears = [], []
    terminal = None
    last_pile = frozenset()
    last_confirmed = None
    area_bound = dict(
        placements=0, frame=None, picture=None, visible_cells=0, observed_cleared_rows=0
    )
    previous = None
    previous_landing = None
    for tick, key in sorted(timeline.items()):
        if key not in cache:
            jpeg = picture(key)
            assert sha256(jpeg).hexdigest() == key
            cache[key] = board(jpeg, viewport)
        cells, banner = cache[key]
        if banner:
            if terminal is None:
                terminal = dict(frame=tick, picture=key)
            continue
        assert terminal is None, "A new game after the banner requires a separate count"
        if previous:
            old_tick, old_key, old = previous
            loss = len(old) - len(cells)
            consecutive = tick == old_tick + 1
            # Two cleared rows can look like one if the four landing cells
            # disappeared a tick early and three new cells have just arrived.
            rows = 0
            if consecutive and previous_landing is not None and loss >= 2:
                rows = split_clear(previous_landing, old, cells)
            if consecutive and not rows and loss > 4:
                # At most four active squares may enter or leave the visible field.
                possible = [n for n in range(1, 5) if abs(loss - 10 * n) <= 4]
                assert len(possible) == 1
                rows = possible[0]
            if rows:
                clears.append(dict(frame=tick, rows=rows, before=old_key, after=key))
            previous_landing = old if consecutive and loss == 4 else None
        # Each placement contributes four fixed cells. A row clear removes ten.
        # Up to four cells in this picture can still belong to the falling piece.
        removed_rows = sum(c["rows"] for c in clears)
        minimum = max(0, (len(cells) + 10 * removed_rows - 4 + 3) // 4)
        if minimum > area_bound["placements"]:
            area_bound = dict(
                placements=minimum,
                frame=tick,
                picture=key,
                visible_cells=len(cells),
                observed_cleared_rows=removed_rows,
            )
        previous = tick, key, cells
        top = frozenset((r, c) for r, c in cells if r < 3)
        pile = cells - top
        # A separate piece is visible at the entrance with two clear rows below it.
        if not (0 < len(top) <= 4) or any(r < 5 for r, _ in pile):
            continue
        if not any(r == 0 for r, _ in top) or pile == last_pile:
            continue
        added = set(pile - last_pile)
        if last_pile <= pile and len(added) == 4:
            group = {next(iter(added))}
            while True:
                adjacent = {
                    cell
                    for cell in added
                    if any(abs(cell[0] - r) + abs(cell[1] - c) == 1 for r, c in group)
                }
                if adjacent <= group:
                    break
                group |= adjacent
            if group == added:
                occupied_rows = Counter(r for r, _ in pile)
                covered_holes = sum(
                    (r, c) not in pile and any((above, c) in pile for above in range(r))
                    for r in range(20)
                    for c in range(10)
                )
                last_confirmed = dict(
                    frame=tick,
                    picture=key,
                    cells=len(pile),
                    highest_occupied_row=min(occupied_rows),
                    used_columns=len({c for _, c in pile}),
                    fullest_row=max(occupied_rows.values()),
                    covered_holes=covered_holes,
                )
                confirmed.append(
                    dict(
                        frame=tick,
                        picture=key,
                        new_cells=sorted(added),
                        pile_cells=len(pile),
                    )
                )
        last_pile = pile
    return dict(
        confirmed_piece_placements=len(confirmed),
        area_lower_bound=area_bound,
        last_confirmed_pile=last_confirmed,
        placements=confirmed,
        pictured_row_clears=sum(c["rows"] for c in clears),
        clears=clears,
        terminal=terminal,
        last_picture=timeline[max(timeline)],
    )


def measure_episode(archive, rules):
    files = contents(archive)
    desc = rules["rules"]
    row = measure_run(
        files,
        rules["notebook"],
        rules["game"],
        desc["viewport"],
        rules["day"],
        rules["seconds"],
        desc["description"],
        desc["controls"],
        False,
        picture_counter=count_pile,
    )
    replies = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    requested, sequences = Counter(), Counter()
    for reply in replies:
        tool, params = reply["tool"], reply["params"]
        if tool == "press_key":
            requested[params["key"]] += 1
        elif tool == "sequence":
            for step in params["steps"]:
                for key in step["keys"]:
                    requested[key] += 1
                    sequences[(key, step["duration_frames"])] += 1
    row["requested_key_segments"] = dict(sorted(requested.items()))
    row["sequence_segments"] = [
        dict(key=key, frames=frames, count=n)
        for (key, frames), n in sorted(sequences.items())
    ]
    row["organizer_score"] = json.loads(files["gga_run_details.json"])[
        "per_game_results"
    ][0]["score"]
    return row


def check():
    rules = json.loads((HERE / "protocol.json").read_bytes())
    return measure_episode(HERE / "baseline.tar.xz", rules)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
