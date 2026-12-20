"""Recompute the effect of each delivered click from the independent pixel referee."""

from hashlib import sha256
import json
import tarfile

from play import BOARDS
from records import HERE, Records
from referee import Referee


def inspect(rec, case, book, counters):
    meta = rec.json(case + "/case.json")
    opening = rec.json(case + "/opening.json")
    end = rec.json(case + "/end.json")
    assert meta["notebook"] == book
    side, width = meta["side"], meta["width"]
    ref = Referee(rec.jpeg(opening["image"]), side, width)
    assert [ref.x, ref.y, ref.x + 32 * side, ref.y + 32 * side] == opening["box"]
    rows = rec.rows(case)
    first = ref.board(rec.jpeg(opening["image"]))
    board = first
    accepted = []
    observed = []
    faults = []
    pending = None
    verified = 0
    prior = {}
    for i, row in enumerate(rows):
        image = ref.board(rec.jpeg(row["image"]))
        observed.append(image)
        assert (
            row["prior"] == prior and row["next_receipt"]["frame"] == row["frame"] + 4
        )
        assert row["next_receipt"]["tool"] == row["delivered_tool"]
        assert row["next_receipt"]["ok"] is row["verdict"].get("ok", True)
        assert row["next_receipt"]["error"] == row["verdict"].get("error")
        if i:
            assert row["frame"] == rows[i - 1]["frame"] + 4
        assert row["relay_ms"] >= 0
        if pending is not None and image == pending:
            verified += 1
            board = pending
            pending = None
        intended, actual = row["tool"], row["delivered_tool"]
        assert intended in ("click", "skip") and actual in ("click", "skip")
        if row["controlled_fault"]:
            assert (
                intended == "click"
                and len(accepted) == 2
                and not faults
                and image == board
            )
            if meta["mode"] == "refusal":
                assert actual == "click" and row["delivered_params"] == dict(
                    row["params"], x=-1
                )
                assert (
                    row["verdict"]["ok"] is False
                    and "outside" in row["verdict"]["error"]
                )
            else:
                assert (
                    meta["mode"] == "substitution"
                    and actual == "skip"
                    and row["delivered_params"] == {}
                )
                assert "unusable reply" in row["next_receipt"]["notice"]
            faults.append(i)
        else:
            assert (
                actual == intended
                and row["params"] == row["delivered_params"]
                and row["next_receipt"]["ok"] is True
            )
        if actual == "click" and row["next_receipt"]["ok"]:
            assert pending is None and image == board
            pending = ref.project(image, row["params"])
            assert pending != board
            accepted.append([row["params"]["x"], row["params"]["y"]])
        prior = row["next_receipt"]
    final = ref.board(rec.jpeg(end["final"]))
    if pending is not None and pending == final:
        verified += 1
        board = pending
        pending = None
    assert pending is None and verified == len(accepted) == end["accepted_clicks"]
    assert final == board and end["final_frame"] == rows[-1]["frame"] + 4
    assert end["requested_clicks"] == sum(r["tool"] == "click" for r in rows)
    start, stop = counters["opening"], counters["final"]
    assert (
        start["source_image"] == opening["image"]
        and stop["source_image"] == end["final"]
    )
    assert (
        not start["completed"]
        and start["moves"] == 0
        and stop["moves"] == len(accepted)
        and start["limit"] == stop["limit"]
    )
    finished = bool(
        stop["completed"] and stop["moves"] <= stop["limit"] and len(set(final)) == 1
    )
    if finished:
        assert end["stop"] == "uniform board and seven waits" and all(
            r["tool"] == "skip" for r in rows[-7:]
        )
    retry = None
    if faults:
        index = faults[0]
        unchanged = observed[index]
        following = next(
            (j for j in range(index + 1, len(rows)) if observed[j] == unchanged), None
        )
        assert following is not None and all(
            b is None for b in observed[index + 1 : following]
        )
        if (
            rows[following]["tool"] == "click"
            and rows[following]["params"] == rows[index]["params"]
        ):
            retry = (rows[following]["frame"] - rows[index]["frame"]) / 20
        if meta["role"] == "parent":
            assert len(rows) - index - 1 == 10 and all(
                r["tool"] == "skip" for r in rows[index + 1 :]
            )
            assert all(b == unchanged for b in observed[index + 1 :])
    assert len(faults) == int(meta["mode"] != "clean")
    return dict(
        action_digest=sha256(
            json.dumps(
                [[r["frame"], r["image"], r["tool"], r["params"]] for r in rows],
                separators=(",", ":"),
                sort_keys=True,
            ).encode()
        ).hexdigest(),
        accepted=accepted,
        observations=len(rows),
        verified=verified,
        finished=finished,
        limit=stop["limit"],
        refused_clicks=len(faults) if meta["mode"] == "refusal" else 0,
        substituted_skips=len(faults) if meta["mode"] == "substitution" else 0,
        retry_s=retry,
        opening=sha256(bytes(first)).hexdigest(),
        prior_to_fault=observed[faults[0]] if faults else None,
    )


def games():
    ids = json.loads((HERE / "identity.json").read_bytes())
    counters = json.loads((HERE / "counters.json").read_bytes())
    with tarfile.open(HERE / "observations.tar.xz") as tape:
        rec = Records(tape)
        kit = rec.json("kit.json")
        with tarfile.open(HERE / "upstream.tar.xz") as upstream:
            for filename, wanted in kit["assets"].items():
                raw = upstream.extractfile("upstream/" + filename.split("/")[-1]).read()
                assert sha256(raw).hexdigest() == wanted
        games = {}
        gates = {}
        for role in ("parent", "candidate"):
            log = (
                tape.extractfile(role + "-server/server.log")
                .read()
                .decode()
                .splitlines()
            )
            assert (
                sum(
                    line.startswith("[GGA InferenceServer] Loaded agent:")
                    for line in log
                )
                == 1
            )
            assert "[GGA InferenceServer] Agent error:" not in log
            assert (
                rec.json(role + "-server/listening.json")["notebook_sha256"]
                == ids[role]
            )
        for side, width, seed, fault in BOARDS:
            reports = {}
            for mode in ("clean", fault):
                for role in ("parent", "candidate"):
                    key = f"{seed}-{role}-{mode}"
                    meta = rec.json(key + "/case.json")
                    assert (
                        meta["side"],
                        meta["width"],
                        meta["seed"],
                        meta["mode"],
                        meta["role"],
                    ) == (side, width, seed, mode, role)
                    reports[role, mode] = games[key] = inspect(
                        rec, key, ids[role], counters[key]
                    )
            image = rec.json(f"{seed}-candidate-{fault}/end.json")["final"]
            assert (HERE / f"finish-{side}.jpg").read_bytes() == rec.jpeg(image)
            clean = reports["candidate", "clean"]
            current = reports["parent", "clean"]
            old, new = reports["parent", fault], reports["candidate", fault]
            assert (
                len({r["opening"] for r in reports.values()}) == 1
                and len({r["limit"] for r in reports.values()}) == 1
            )
            assert (
                old["prior_to_fault"] == new["prior_to_fault"]
                and old["accepted"][:2] == new["accepted"][:2] == clean["accepted"][:2]
            )
            gates[str(seed) + "_clean"] = (
                current["finished"]
                and clean["finished"]
                and current["accepted"] == clean["accepted"]
            )
            gates[str(seed) + "_recovery"] = (
                not old["finished"]
                and old["verified"] == 2
                and new["finished"]
                and new["retry_s"] == 0.2
                and new["accepted"] == clean["accepted"]
            )
    return dict(games=games, criteria=gates)


if __name__ == "__main__":
    print(json.dumps(games(), indent=2))
