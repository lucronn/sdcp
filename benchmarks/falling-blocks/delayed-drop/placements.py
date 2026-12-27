"""Compare the first picture of each settled pile over the two recorded games."""
from argparse import ArgumentParser
import json
from pathlib import Path

from measure_drop import recording
from visibility import acknowledged
from check_games import separated
from measure import board


def placements(folder, case, role, game):
    camera = recording(folder / f"{case}-{role}.tar.xz")
    entries = []
    for tick, key in camera.timeline.items():
        if key == camera.timeline.get(tick - 1):
            continue
        cells, ended = board(camera.pictures[key], (848, 720))
        if ended:
            break
        pile = separated(cells)
        # A redraw can restore the lower pile after the full bar leaves row zero.
        if not pile and tick > 1:
            top = {p for p in cells if p[0] < 4}
            if len(top) == 4 and all(r == 1 for r, _ in top):
                previous, _ = board(camera.pictures[camera.timeline[tick - 1]], (848, 720))
                earlier = {p for p in previous if p[0] < 4}
                if {(r + 1, c) for r, c in earlier} == top and separated(previous):
                    pile = cells - top
        if not pile or (entries and pile == entries[-1][1]):
            continue
        rows = sum(len(event["rows"]) for event in game["clears"]
                   if event["frame"] <= tick and event["verified"])
        if len(pile) + 10 * rows != 4 * (len(entries) + 1):
            raise ValueError(f"{case}/{role}/{tick} could not count consecutive placements")
        entries.append((tick, pile, rows))
    if game["ending_pile"]:
        assert len(entries) == game["ending_pile"]["pieces_placed"]
    return entries


def compare(folder, case, pair):
    old, new = [placements(folder, case, role, pair[role]) for role in ("selected", "trial")]
    shared = []
    for i, ((left, before, left_rows), (right, after, right_rows)) in enumerate(zip(old, new), 1):
        if before != after or left_rows != right_rows:
            break
        shared.append(dict(piece=i, rows=left_rows, old=left, new=right, lead_s=(left - right) / 20))
    first = pair["first_change"]
    following = next((e for e in shared if first and min(e["old"], e["new"]) > first), None)
    return dict(selected=len(old), trial=len(new), shared=len(shared), first_after_change=following,
                last_match=shared[-1] if shared else None)


def redraw(folder):
    """Follow the first divergence in the piles on board U."""
    old, new = [recording(folder / f"u-{role}.tar.xz") for role in ("selected", "trial")]
    assert old.seed == new.seed
    landing = new.board_at(1535).keys()
    blank = new.board_at(1536).keys()
    lost = landing - blank
    assert lost == {(17, 8), (17, 9), (18, 9), (19, 9)}
    assert blank - landing == {(0, col) for col in range(3, 7)}
    assert new.board_at(1537).keys() == landing | {(1, col) for col in range(3, 7)}
    assert all(new.timeline[t] == old.timeline[t + 120] for t in range(1537, 1545))
    for camera, tick in ((new, 1536), (old, 1656)):
        before, after = camera.turns[tick // 4 - 1:tick // 4 + 1]
        assert before["key"] == "ArrowLeft" and acknowledged(before, after)
    assert old.turns[1660 // 4 - 1]["key"] == "ArrowLeft"
    assert new.turns[2112 // 4 - 1]["key"] == "ArrowDown"
    waits = new.turns[1540 // 4 - 1:2112 // 4 - 1]
    assert all(t["tool"] == "skip" for t in waits)
    assert old.board_at(1724).keys() - landing == {(18, col) for col in range(1, 5)}
    assert new.board_at(2108).keys() - landing == {(16, col) for col in range(2, 6)}
    return dict(missing_at=1536, restored_at=1537, matching_picture=new.timeline[1540],
                first_wait=waits[0]["frame"], last_wait=waits[-1]["frame"],
                waits=len(waits), wait_s=len(waits) / 5)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Enable checks")
    study = Path(__file__).resolve().parent
    args = cli.parse_args()
    games = json.loads((study / "results.json").read_bytes())["boards"]
    report = dict(boards={k: compare(study, k, v) for k, v in games.items()}, redraw=redraw(study))
    if args.check:
        assert json.loads((study / "placements.json").read_bytes()) == report
        print(report["redraw"])
    else:
        print(json.dumps(report, indent=2))
