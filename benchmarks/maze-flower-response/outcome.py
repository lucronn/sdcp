"""Check a live response forecast and any resulting harvest against archived organizer pictures."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from survey import ARROWS, accepted, distance, flowers, response
from verify import first_moves, read_picture

VECTORS = {
    "ArrowUp": (0, -1),
    "ArrowDown": (0, 1),
    "ArrowLeft": (-1, 0),
    "ArrowRight": (1, 0),
}


def delta(a, b):
    return a % 30 - b % 30, a // 30 - b // 30


def geometry(rows, frame):
    old, wait, now = (rows[frame + i] for i in (-8, -4, 0))
    assert accepted(wait, old) and accepted(now, wait)
    assert (
        wait["tool"] == "skip"
        and old["maze_tiles"] == wait["maze_tiles"]
        and old["hud"] == wait["hud"]
    )
    board, previous = now["maze_tiles"], old["maze_tiles"]
    player = board.index("@")
    (flower,) = [i for i in flowers(board) if distance(player, i) <= 3]
    (prior,) = [i for i in flowers(previous) if distance(flower, i) <= 1]
    approach = old["params"]["key"]
    assert (
        player == previous.index("@") + ARROWS[approach]
        and distance(player, previous.index("@")) == 1
    )
    walls = set()
    for key, offset in ARROWS.items():
        j = flower + offset
        if not 0 <= j < 600 or distance(j, flower) != 1 or board[j] == "#":
            walls.add(VECTORS[key])
    vectors = (
        delta(player, flower),
        delta(prior, flower),
        VECTORS[approach],
        VECTORS[now["params"]["key"]],
    )
    return flower, vectors, walls


def predicted_positions(earlier, observed, current):
    flower, features, walls = earlier
    origin, target, terrain = current
    result = set()
    for transpose in (False, True):
        for sx in (-1, 1):
            for sy in (-1, 1):

                def transform(v):
                    a, b = (v[1], v[0]) if transpose else v
                    return sx * a, sy * b

                if (
                    tuple(map(transform, features)) == target
                    and set(map(transform, walls)) == terrain
                ):
                    dx, dy = transform(delta(observed, flower))
                    result.add(origin + dx + 30 * dy)
    return result


def verify(folder):
    raw = not (folder / "run.json.gz").exists()
    if raw:
        turns = list(
            map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
        )
        path = folder / "arrivals.jsonl"
        events = (
            list(map(json.loads, path.read_bytes().splitlines()))
            if path.exists()
            else []
        )
    else:
        turns = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))[
            "turns"
        ]
        events = json.loads((folder / "arrivals.json").read_bytes())
    rows = {r["frame"]: r for r in turns}

    def picture(row):
        f, digest = row["frame"], row["image_sha256"]
        file = (
            folder / f"flower-{f}.jpg"
            if raw
            else folder / "pictures" / (digest + ".jpg")
        )
        assert sha256(file.read_bytes()).hexdigest() == digest
        assert read_picture(file) == (row["maze_tiles"], row["hud"])

    result = []
    for event in (e for e in events if e["kind"] == "choice"):
        f = event["frame"]
        if raw and f + 36 > max(rows):
            continue
        a = rows[f]
        assert a["tool"] == event["tool"] == "press_key" and a["params"] == event[
            "issued"
        ] == {"key": event["key"]}
        current = geometry(rows, f)
        predicted = event["expected"]
        assert event["destination"] == a["maze_tiles"].index("@") + ARROWS[event["key"]]
        assert (
            a["maze_tiles"][event["destination"]] in ".b"
            and distance(predicted, event["destination"]) == 1
        )
        assert current[0] == event["flower"]
        s, t = event["witnesses"]
        assert s < t < f
        source_destinations = []
        for early, later in ((s, t), (t, f)):
            assert any(
                r.get("hud") and r["hud"]["floor"] != rows[early]["hud"]["floor"]
                for stamp, r in rows.items()
                if early < stamp <= later
            )
            assert any(e["kind"] == "sample" and e["frame"] == early for e in events)
            old = geometry(rows, early)
            source = response(rows, early)
            assert source is not None
            _, arrow, flower, landing = source
            assert arrow == rows[early]["params"]["key"] and flower == old[0]
            source_destinations.append(rows[early]["maze_tiles"][landing])
            assert predicted_positions(old, landing, current) == {predicted}
            for offset in (-8, 0, 8):
                picture(rows[early + offset])
        charges = first_moves(a["maze_tiles"], a["hud"]["battery"])
        assert (charges[event["ordinary"]], charges[event["key"]]) == (
            event["ordinary_exit"],
            event["trial_exit"],
        )
        assert charges[event["key"]] > max(0, charges[event["ordinary"]])
        if event["best_if_short"] is not None:
            assert (
                max(charges.values())
                == event["best_if_short"]
                == charges[event["key"]]
                < event["reserve"]
            )
        picture(a)
        summary = dict(
            frame=f,
            source_arrows=[rows[i]["params"]["key"] for i in (s, t)],
            ordinary=event["ordinary"],
            actual_arrow=event["key"],
            witnesses=[s, t],
            exit_by_arrow=charges,
            predicted_flower=predicted,
            predicted_tile=a["maze_tiles"][predicted],
            prior_destination_tiles=source_destinations,
        )
        hold, after = rows.get(f + 4), rows.get(f + 8)
        if (
            not hold
            or not after
            or not after.get("maze_tiles")
            or not after.get("hud")
            or after["hud"]["floor"] != a["hud"]["floor"]
            or not accepted(hold, a)
            or not accepted(after, hold)
            or hold["tool"] != "skip"
            or hold["maze_tiles"] != a["maze_tiles"]
            or hold["hud"] != a["hud"]
        ):
            result.append(dict(**summary, outcome="unverified action window"))
            continue
        picture(after)
        landings = [
            i for i in flowers(after["maze_tiles"]) if distance(i, current[0]) <= 1
        ]
        if len(landings) != 1:
            result.append(dict(**summary, outcome="ambiguous flower position"))
            continue
        actual = landings[0]
        player = after["maze_tiles"].index("@")
        if any(
            i != current[0] and distance(i, actual) <= 1
            for i in flowers(a["maze_tiles"])
        ):
            result.append(dict(**summary, outcome="ambiguous source flower"))
            continue
        if (
            player != event["destination"]
            or player != a["maze_tiles"].index("@") + ARROWS[event["key"]]
        ):
            result.append(
                dict(
                    **summary,
                    outcome="player did not reach the forecast square",
                    player=player,
                )
            )
            continue
        harvest = None
        if distance(actual, player) == 1:
            # A later reply cannot credit the setup arrow. Follow the first
            # subsequent harvest command only until the next new control.
            issued = None
            previous = after
            for stamp in range(f + 8, min(f + 36, max(rows)) + 1, 4):
                current_row = rows.get(stamp)
                if (
                    not current_row
                    or not current_row.get("maze_tiles")
                    or not current_row.get("hud")
                    or current_row["hud"] != after["hud"]
                    or current_row["maze_tiles"].index("@") != player
                    or current_row["maze_tiles"][actual] != "f"
                    or (stamp > f + 8 and not accepted(current_row, previous))
                ):
                    break
                if current_row["tool"] != "skip":
                    issued = current_row
                    break
                previous = current_row
            key = issued["params"].get("key") if issued else None
            if (
                issued
                and issued["tool"] == "press_key"
                and key in ARROWS
                and player + ARROWS[key] == actual
            ):
                prev = issued
                for j in range(stamp + 4, min(f + 36, max(rows)) + 1, 4):
                    observed = rows.get(j)
                    if (
                        not observed
                        or not accepted(observed, prev)
                        or not observed.get("hud")
                    ):
                        break
                    if (
                        observed["hud"]["floor"] == issued["hud"]["floor"]
                        and observed.get("maze_tiles")
                        and observed["maze_tiles"].index("@") == player
                        and observed["hud"]["nutrients"]
                        == issued["hud"]["nutrients"] + 1
                        and observed["hud"]["battery"]
                        == min(49, issued["hud"]["battery"] + 10)
                    ):
                        picture(issued)
                        picture(observed)
                        harvest = dict(
                            issued=stamp,
                            observed=j,
                            nutrients=observed["hud"]["nutrients"],
                        )
                        break
                    if observed["tool"] != "skip":
                        break
                    prev = observed
        result.append(
            dict(
                **summary,
                observed_flower=actual,
                forecast_correct=actual == predicted,
                player=player,
                adjacent=distance(actual, player) == 1,
                harvest=harvest,
            )
        )
    return result


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve()), indent=2))
