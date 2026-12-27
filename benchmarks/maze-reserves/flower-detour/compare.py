"""Compare the two new games with both previous November 26 cameras and receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "nearby-exit"
sys.path.insert(0, str(OLD))
from check import check_game, read, turns, clean_receipt
from restore_pair import restore_member

DATE = "2035-11-26"
SECONDS = 240


def load_game(folder, host, assets, role="trial"):
    assets.mkdir(parents=True, exist_ok=True)
    manifest = read(folder / "archives.json")
    sources = manifest["pairs"][host + "-nov26"]
    file = restore_member(sources["practice-records.tar.gz"], manifest, assets)
    config = read(folder / "study.json")
    if folder == OLD:
        pin = read(folder / config["pins"][role])
        card = read(OLD / "ubuntu-nov26.json")["players"][role]
    else:
        pin = read(folder / config["trial_package"])
        assert pin["notebook"] == read(folder / config["pins"][role])["notebook"]
        card = None
    return verified_game(file, role, DATE, SECONDS, pin, card)


def verified_game(file, role, day, seconds, pin, card=None):
    if card is None:
        with tarfile.open(file) as archive:
            meta = json.load(archive.extractfile(role + "/audit.json"))
            rows = turns(archive, role)
        assert meta["agent"] == pin["agent"]
        card = dict(meta, complete=meta["clock_complete"] and meta["wall_capped_s"] is None,
                    peak_200=max(r["hud"]["score"] for r in rows if r.get("hud") and r["seconds"] < 200),
                    clean_acknowledgments=sum(clean_receipt(b, a) for a, b in zip(rows, rows[1:])))
    rows, opening, valid = check_game(file, role, card, day, seconds, pin["notebook"])
    assert valid, (day, role)
    arrival = next((r for r in rows if (r.get("hud") or {}).get("floor") == 3), None)
    view = dict(notebook=pin["notebook"], seed=card["seed"], replies=card["matched_actions"],
                receipts=card["clean_acknowledgments"], peak=card["pictured_peak"],
                floor_three=dict(frame=arrival["frame"], seconds=arrival["seconds"], **arrival["hud"])
                if arrival else None)
    return rows, opening, view


def move(row):
    return row["tool"], row["params"]


def fork(before, after):
    pairs = list(zip(before, after, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    i = next(i for i, (a, b) in enumerate(pairs) if move(a) != move(b))
    same = next((n for n, (a, b) in enumerate(pairs) if a["image_sha256"] != b["image_sha256"]), len(pairs))
    a, b = pairs[i]
    registered = read(HERE / "prefix.json")["first_change"]
    assert i == 99 and a["frame"] == 400 and same > i
    assert a["image_sha256"] == registered["sha256"]
    assert list(move(a)) == registered["recorded"] and list(move(b)) == registered["proposed"]
    assert a["maze_tiles"] == b["maze_tiles"] and a["hud"] == b["hud"] == registered["hud"]
    assert a["maze_tiles"].index("@") == 130
    return dict(first_changed_frame=a["frame"], matched_moves=i, matched_pictures=same,
                earlier=a["key"], detour=b["key"], sha256=a["image_sha256"])


def check_pickup(rows):
    by_frame = {r["frame"]: r for r in rows}
    def position(frame):
        return by_frame[frame]["maze_tiles"].index("@")

    assert by_frame[400]["key"] == "ArrowLeft" and position(400) == 130
    assert by_frame[404]["previous"]["received_frame"] <= 404
    assert position(408) == 129 and by_frame[408]["hud"]["battery"] == 27
    assert position(432) == 98 and by_frame[432]["key"] == "ArrowUp"
    assert by_frame[436]["maze_tiles"][68] == "f" and by_frame[444]["maze_tiles"][68] == "."
    assert by_frame[436]["hud"]["nutrients"] == 1 and by_frame[440]["hud"]["nutrients"] == 2
    assert by_frame[440]["key"] == "ArrowDown" and by_frame[444]["maze_tiles"].count("f") == 2
    assert by_frame[452]["maze_tiles"][127] == "b" and position(456) == 127
    assert by_frame[456]["hud"]["battery"] - by_frame[452]["hud"]["battery"] == 5
    return [dict(frame=n, seconds=by_frame[n]["seconds"], player=position(n), key=by_frame[n]["key"],
                 charge=by_frame[n]["hud"]["battery"], nutrients=by_frame[n]["hud"]["nutrients"],
                 flowers=by_frame[n]["maze_tiles"].count("f"), jpeg=by_frame[n]["image_sha256"])
            for n in (400, 408, 432, 440, 444, 456)]


def nutrients_by_floor(earlier, trial, *, trial_label="detour"):
    """Find when the extra nutrient first appears and when the lead changes."""
    def entries(rows):
        seen = {}
        for row in rows:
            hud = row.get("hud")
            if hud:
                seen.setdefault(hud["floor"], (row["seconds"], hud["nutrients"]))
        return seen

    left, right = entries(earlier), entries(trial)
    changes = []
    last = 0
    for floor in sorted(left.keys() & right.keys()):
        before, after = left[floor], right[floor]
        delta = after[1] - before[1]
        if delta != last:
            changes.append({"floor": floor, "earlier_s": before[0], trial_label + "_s": after[0],
                            "earlier": before[1], trial_label: after[1], "difference": delta})
            last = delta
    return changes


def later_return(earlier, detour):
    """Locate the same visible room on the two different game clocks."""
    def sequence(rows, start):
        pictures = rows[start // 4 - 1:start // 4 + 7:2]
        assert all(r["hud"]["floor"] == 12 for r in pictures)
        return [dict(frame=r["frame"], seconds=r["seconds"], position=r["maze_tiles"].index("@"),
                     charge=r["hud"]["battery"], nutrients=r["hud"]["nutrients"],
                     key=r["key"], jpeg=r["image_sha256"]) for r in pictures]

    first, second = 1792, 1904
    board = earlier[first // 4 - 1]["maze_tiles"]
    assert board == detour[second // 4 - 1]["maze_tiles"]
    assert board[368:371] == "@.f"
    a, b = sequence(earlier, first), sequence(detour, second)
    assert [r["key"] for r in a[:3]] == ["ArrowRight", "ArrowDown", "ArrowRight"]
    assert [r["position"] for r in b] == [368, 338, 368, 338]
    assert a[-1]["nutrients"] == a[0]["nutrients"] + 1 == b[0]["nutrients"] == b[-1]["nutrients"]
    return dict(earlier=a, detour=b)


def last_flower(earlier, detour):
    """Compare the final two-step exit at identical positions, counters and tiles."""
    a, b = earlier[4772 // 4 - 1], detour[4776 // 4 - 1]
    assert a["hud"] == b["hud"] and a["maze_tiles"] == b["maze_tiles"]
    assert a["hud"] == dict(floor=30, battery=39, nutrients=41, score=1230)
    cells = a["maze_tiles"]
    assert cells[366:368] == "f>" and cells[396:398] == "@."
    assert a["key"] == "ArrowUp" and b["key"] == "ArrowRight"
    assert earlier[-5]["hud"]["nutrients"] == 42 and earlier[-4]["maze_tiles"][366] == "."
    assert earlier[-1]["hud"]["floor"] == detour[-2]["hud"]["floor"] == 31
    assert detour[-2]["hud"]["nutrients"] == 41
    return {name: dict(frame=row["frame"], seconds=row["seconds"], key=row["key"],
                       remaining_frames=SECONDS * row["fps"] - row["frame"],
                       jpeg=row["image_sha256"], **row["hud"])
            for name, row in (("earlier", a), ("detour", b))}


def compare(original, mac, ubuntu):
    games = {
        "selected": load_game(OLD, "ubuntu", original, "parent"),
        "earlier": load_game(OLD, "ubuntu", original),
        "detour": load_game(HERE, "ubuntu", ubuntu),
        "mac": load_game(HERE, "mac", mac),
    }
    cards = {key: game[2] for key, game in games.items()}
    assert len({c["seed"] for c in cards.values()}) == 1
    assert games["selected"][1] == games["earlier"][1] == games["detour"][1]

    def without_jpegs(obj):
        return {k: v for k, v in obj.items() if k != "images"}

    assert without_jpegs(games["mac"][1]) == without_jpegs(games["detour"][1])
    both = list(zip(games["detour"][0], games["mac"][0], strict=True))
    same = dict(frames=sum(a["frame"] == b["frame"] for a, b in both),
                moves=sum(move(a) == move(b) for a, b in both),
                boards=sum(a.get("maze_tiles") == b.get("maze_tiles") for a, b in both),
                counters=sum(a.get("hud") == b.get("hud") for a, b in both))
    same_images = sum(a["image_sha256"] == b["image_sha256"] for a, b in both)
    new = cards["detour"]
    score = new["peak"]["score"]
    previous = cards["earlier"]["peak"]["score"]
    selected = cards["selected"]["peak"]["score"]
    assert (previous, selected) == (1302, 1333)
    checks = dict(cross_host=all(n == len(both) for n in same.values()),
                  four_nutrients=new["floor_three"]["nutrients"] >= 4,
                  beat_earlier=score > previous, matched_or_beat_selected=score >= selected)
    return dict(games=cards, fork=fork(games["earlier"][0], games["detour"][0]),
                pickup=check_pickup(games["detour"][0]),
                nutrient_changes=nutrients_by_floor(games["earlier"][0], games["detour"][0]),
                floor_twelve=later_return(games["earlier"][0], games["detour"][0]),
                floor_thirty=last_flower(games["earlier"][0], games["detour"][0]),
                same_across_hosts=dict(same, jpegs=same_images),
                delta_earlier=score - previous, delta_selected=score - selected,
                checks=checks, expand=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for folder in ("original", "mac", "ubuntu"):
        cli.add_argument(folder, type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
