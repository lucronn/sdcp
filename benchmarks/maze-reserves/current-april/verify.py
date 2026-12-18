"""Read a complete April maze game and check where depleted attempts ran short of charge."""

import csv
import gzip
import json
import sys
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "maze-exits"
sys.path.insert(0, str(STUDY))
from maze_pixels import (
    WIDTH,
    counters,
    read_picture,
    stationary_exit_charge,
    walking_distances,
)

FIELDS = ("floor", "battery", "nutrients", "score")
ARROWS = {"ArrowLeft": -1, "ArrowRight": 1, "ArrowUp": -WIDTH, "ArrowDown": WIDTH}


def accepted(row, issued):
    ticket = row["previous"]
    return (
        ticket.get("ok") is True
        and ticket.get("frame") == row["frame"]
        and ticket.get("tool") == issued["tool"]
        and not any(ticket.get(k) for k in ("error", "notice", "replaced", "dropped"))
        and issued["frame"]
        < ticket["run_frame"]
        <= ticket["received_frame"]
        <= row["frame"]
    )


def board(row):
    b = row.get("maze_tiles")
    h = row.get("hud")
    if (
        not b
        or len(b) != 600
        or b.count("@") != 1
        or b.count(">") != 1
        or not h
        or h["score"] != h["floor"] * h["nutrients"]
    ):
        return None
    return b


@lru_cache(maxsize=1024)
def available(b, charge):
    return stationary_exit_charge(b.replace("f", "."), charge)


def minimum(b):
    if available(b, 50) < 1:
        return None
    low, high = 1, 50
    while low < high:
        middle = (low + high) // 2
        if available(b, middle) >= 1:
            high = middle
        else:
            low = middle + 1
    return low


def first_moves(layout, charge):
    start = layout.index("@")
    terrain = layout.replace("@", ".")
    moves = {}
    for key, offset in ARROWS.items():
        dest = start + offset
        if (
            not 0 <= dest < len(layout)
            or abs(start % WIDTH - dest % WIDTH) > 1
            or layout[dest] not in ".b>"
        ):
            continue
        left = min(49, charge + 5) if layout[dest] == "b" else charge - 1
        if left <= 0 and layout[dest] != ">":
            moves[key] = -1
            continue
        moves[key] = (
            left
            if layout[dest] == ">"
            else available(terrain[:dest] + "@" + terrain[dest + 1 :], left)
        )
    return moves


@lru_cache(maxsize=1)
def historical_rows():
    with gzip.open(HERE.parent / "apr-trial.csv.gz", "rt") as stream:
        return list(csv.DictReader(stream))


def earlier_occurrences(first, last):
    trace = historical_rows()
    matches = []
    for i, row in enumerate(trace[:-2]):
        if (row["image"], row["tool"], row["key"]) != (
            first["image_sha256"],
            first["tool"],
            first["params"]["key"],
        ):
            continue
        for end in trace[i + 1 : i + 3]:
            if end["image"] == last["image_sha256"]:
                matches.append(
                    {"issued": int(row["frame"]), "pictured_result": int(end["frame"])}
                )
                break
    return matches


def terminal_floor(turns, end):
    floor = end["floor"]
    room = [r for r in turns if r.get("hud", {}).get("floor") == floor and board(r)]
    if not room:
        return None
    first, b = room[0], board(room[0])
    report = {
        "floor": floor,
        "first_board_frame": first["frame"],
        "source": first["image_sha256"],
        "entry_charge": first["hud"]["battery"],
        "minimum_stationary_charge": minimum(b),
        "best_stationary_exit_charge": available(b, first["hud"]["battery"]),
        "walking_steps": walking_distances(b),
    }
    reference = STUDY / "pictures" / (first["image_sha256"] + ".jpg")
    if not reference.exists():
        reference = HERE.parent / "pictures" / reference.name
    if reference.exists():
        assert sha256(reference.read_bytes()).hexdigest() == first["image_sha256"]
        layout, visible = read_picture(reference)
        assert (
            visible == first["hud"]
            and walking_distances(layout) == report["walking_steps"]
        )
        report["archived_entry_picture"] = str(reference.relative_to(HERE.parents[1]))
    report["last_route_lost"] = last_loss(room, 1)
    previous = [
        r for r in turns if r.get("hud", {}).get("floor") == floor - 1 and board(r)
    ]
    reserve = report["minimum_stationary_charge"]
    if previous and reserve and first["hud"]["battery"] < reserve:
        prior = previous[0]
        report["previous_floor"] = {
            "floor": floor - 1,
            "first_board_frame": prior["frame"],
            "charge": prior["hud"]["battery"],
            "best_stationary_exit_charge": available(
                board(prior), prior["hud"]["battery"]
            ),
            "last_move_losing_next_floor_reserve": last_loss(previous, reserve),
        }
    return report


def last_loss(room, target):
    # Each claimed loss requires an accepted arrow and the actual later tile and charge.
    latest = None
    for index, left in enumerate(room[:-1]):
        right = room[index + 1]
        key = left["params"].get("key")
        if (
            left["tool"] != "press_key"
            or key not in ARROWS
            or right["frame"] != left["frame"] + left["grid_frames"]
            or not accepted(right, left)
        ):
            continue
        acknowledged = right["frame"]
        b1, b2 = board(left), board(right)
        if b2.index("@") == b1.index("@"):
            if (
                index + 2 >= len(room)
                or right["tool"] != "skip"
                or right["hud"] != left["hud"]
                or b1.replace("f", ".") != b2.replace("f", ".")
            ):
                continue
            later = room[index + 2]
            if later["frame"] != right["frame"] + right["grid_frames"] or not accepted(
                later, right
            ):
                continue
            right, b2 = later, board(later)
        i, j = b1.index("@"), b2.index("@")
        if (
            i + ARROWS[key] != j
            or abs(i % WIDTH - j % WIDTH) > 1
            or b1.index(">") != b2.index(">")
            or b1[j] not in ".b"
        ):
            continue
        shape = lambda layout: layout.translate(
            str.maketrans({"@": ".", "f": ".", "b": "."})
        )
        if shape(b1) != shape(b2):
            continue
        if {k for k, tile in enumerate(b1) if tile == "b"} - {j} != {
            k for k, tile in enumerate(b2) if tile == "b"
        }:
            continue
        a, c = left["hud"], right["hud"]
        if a["nutrients"] != c["nutrients"] or c["battery"] != (
            min(49, a["battery"] + 5) if b1[j] == "b" else a["battery"] - 1
        ):
            continue
        before, after = available(b1, a["battery"]), available(b2, c["battery"])
        if before >= target and after < target:
            latest = {
                "issued": left["frame"],
                "acknowledged": acknowledged,
                "observed": right["frame"],
                "key": key,
                "from": [i % WIDTH, i // WIDTH],
                "to": [j % WIDTH, j // WIDTH],
                "charge_before": a["battery"],
                "charge_after": c["battery"],
                "best_exit_before": before,
                "best_exit_after": after,
                "before_source": left["image_sha256"],
                "after_source": right["image_sha256"],
                "first_steps_stationary_exit_charge": first_moves(b1, a["battery"]),
                "earlier_reserve_notebook": earlier_occurrences(left, right),
            }
    return latest


def verify():
    g = json.loads(gzip.decompress((HERE / "run.json.gz").read_bytes()))
    facts = g["practice"]
    [official] = g["official"]
    assert facts["game"] == "blarglike" and facts["practice_date"] == "2026-04-17"
    assert (
        facts["notebook_sha256"]
        == g["served"]
        == "5b1da6dbd7cb1e37b49e683a80345ceb1c4f1f37cc500f7b56c6a420b57aa039"
    )
    assert (
        facts["game_s"] == 600
        and official["status"] == "ok"
        and official["seed"] == facts["seed"]
    )
    assert official["score"] == facts["raw_score"]
    assert pl.read_parquet(HERE / "submission.parquet").to_dicts() == [
        facts["gateway_row"]
    ]
    turns = g["turns"]
    rows = {t["frame"]: t for t in turns}
    assert len(turns) == len(rows) == facts["steps"] == official["steps"]
    earlier = json.loads((STUDY / "comparison.json").read_bytes())["runs"]["apr-before"]
    reserves = json.loads((HERE.parent / "comparison.json").read_bytes())["runs"][
        "apr-trial"
    ]
    assert (reserves["date"], reserves["seed"], reserves["opening_layout"]) == (
        earlier["date"],
        earlier["seed"],
        earlier["opening_layout"],
    )
    assert (
        earlier["date"] == facts["practice_date"] and earlier["seed"] == facts["seed"]
    )
    old_open = next(p for p in earlier["pictures"] if p["role"] == "opening")
    first_open = g["attempts"][0]["opening"]
    assert first_open["sha256"] == old_open["sha256"]
    layout, _ = read_picture(HERE / "pictures" / (first_open["sha256"] + ".jpg"))
    assert sha256(layout.encode()).hexdigest() == earlier["opening_layout"]
    attempts = []
    for i, a in enumerate(g["attempts"]):
        assert a["ordinal"] == i + 1
        for kind in ("opening", "peak", "depletion"):
            point = a.get(kind)
            if point is None:
                continue
            path = HERE / "pictures" / (point["sha256"] + ".jpg")
            digest = sha256(path.read_bytes()).hexdigest()
            assert digest == point["sha256"] == rows[point["frame"]]["image_sha256"]
            with Image.open(path) as im:
                measured = counters(im.convert("RGB"))
            assert all(measured[k] == point[k] for k in FIELDS)
        if i:
            restart = a["restart"]
            assert (
                a["origin"] == "verified_restart"
                and g["attempts"][i - 1]["depletion"]["frame"]
                <= restart["issued_frame"]
            )
            issued = rows[restart["issued_frame"]]
            confirmed = rows[restart["acknowledged_frame"]]
            assert (
                issued["tool"] == "press_key"
                and issued["params"]["key"].lower() == "r"
                and accepted(confirmed, issued)
            )
            assert confirmed["frame"] <= a["opening"]["frame"]
        else:
            assert a["origin"] == "first_opening"
        till = (
            g["attempts"][i + 1]["first_observed_frame"]
            if i + 1 < len(g["attempts"])
            else turns[-1]["frame"] + 1
        )
        section = [r for r in turns if a["first_observed_frame"] <= r["frame"] < till]
        observed = [
            r["hud"]["score"]
            for r in section
            if r.get("hud")
            and r["hud"]["score"] == r["hud"]["floor"] * r["hud"]["nutrients"]
        ]
        assert max(observed) == a["peak"]["score"]
        item = {
            "attempt": i + 1,
            "status": a["status"],
            "peak": a["peak"]["score"],
            "peak_floor": a["peak"]["floor"],
            "peak_picture": a["peak"]["sha256"],
            "peak_frame": a["peak"]["frame"],
        }
        if a["depletion"]:
            end = a["depletion"]
            assert (
                end["battery"] == 0 and end["score"] == end["nutrients"] * end["floor"]
            )
            item["depleted_frame"] = end["frame"]
            item["terminal_floor"] = terminal_floor(
                [t for t in section if t["frame"] <= end["frame"]], end
            )
        attempts.append(item)
    peak = max(a["peak"] for a in attempts)
    assert facts["practice_score"]["value"] == peak
    return {
        "notebook": g["served"],
        "seed": facts["seed"],
        "opening_picture": first_open["sha256"],
        "opening_layout": earlier["opening_layout"],
        "earlier_notebook": earlier["notebook_sha256"],
        "earlier_peak": earlier["peak_score"],
        "later_reserve_notebook": reserves["notebook_sha256"],
        "later_reserve_peak": reserves["peak_score"],
        "current_peak": peak,
        "organizer_raw_score": facts["raw_score"],
        "gateway_row": facts["gateway_row"],
        "turns": len(turns),
        "missing": facts["decision_grid"]["unobserved_points"],
        "errors": sum(facts[k] for k in ("agent_errors", "refused", "dropped")),
        "attempts": attempts,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
