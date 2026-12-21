"""Reconcile the published Linux scorecards with both original organizer results and pictured finishes."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent
sys.path[:0] = [str(PRIOR / "early-turns/full-board"), str(PRIOR)]
from banner import label, models
from check import confirmed, summarize
from pictures import corroborated_merge
from score import panel_readings, templates


def read(path):
    return json.loads(path.read_bytes())


def case(folder, ids, letters, digits):
    result = read(folder / "result.json")
    identity = read(folder / "identity.json")
    config = ids["cases"][folder.name]
    assert identity["notebook"] == result["notebook"] == ids["notebook"]
    assert (
        identity["source"] == ids["source"]
        and identity["game"] == read(PRIOR / "fixture.json")["revision"]
    )
    assert (identity["case"], identity["salt"], identity["day"]) == (
        folder.name,
        config["salt"],
        config["day"],
    )
    practice = read(folder / "practice.json")
    (original,) = read(folder / "gga_run_details.json")["per_game_results"]
    (official,) = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert (
        official == practice["gateway_row"]
        and official["game_id"] == original["game_id"] == "grid-a"
    )
    assert (result["organizer_raw"], result["organizer_parquet"]) == (
        original["score"],
        official["score"],
    )
    assert (
        original["seed"] == practice["seed"] == result["seed"]
        and practice["notebook_sha256"] == identity["notebook"]
    )
    with gzip.open(folder / "boards.jsonl.gz", "rt") as stream:
        rows = list(map(json.loads, stream))
    assert json.loads(json.dumps(summarize(rows, 720))) == read(folder / "moves.json")
    assert (
        rows[0]["image_sha256"]
        == result["opening_picture"]
        == sha256((folder / "opening.jpg").read_bytes()).hexdigest()
    )
    assert (
        rows[-1]["image_sha256"]
        == result["finish_picture"]
        == sha256((folder / "finish.jpg").read_bytes()).hexdigest()
    )
    first = next((r["board"] for r in rows if r["board"] is not None), None)
    assert first == result["opening"]
    seen = {v for r in rows if r["board"] for v in r["board"] if v}
    assert max(seen, default=None) == result["largest_readable_tile"]
    by_frame = {r["frame"]: r for r in rows}
    acks = sum(
        left["key"] is not None
        and right["frame"] == left["frame"] + 4
        and confirmed(right["previous"], left["tool"], right["frame"])
        for left, right in zip(rows, rows[1:])
    )
    assert (
        acks == result["acknowledged_arrows"]
        and sum(r["tool"] == "press_key" for r in rows) == result["arrows"]
    )
    assert result["decisions"] == len(rows) == practice["steps"] == original["steps"]
    cadence = original["cadence_stats"]
    assert result["applied"] == cadence["replies"]
    counts = dict(
        missing=len(set(range(4, 14400, 4)) - by_frame.keys()),
        late_replies=cadence["behind"],
        dropped=cadence["dropped"],
        refused=cadence["refused"],
        action_errors=original["action_errors"],
        participant_errors=practice["agent_errors"],
        input_timeouts=original["render_stats"]["input_timeouts"],
    )
    replay = read(folder / "exact-replay.json")
    assert result["all_action_replay"] == replay and result["delivery"] == counts
    assert result["clean"] == (
        original["status"] == "ok"
        and original["elapsed_s"] == 720
        and len(rows) == cadence["replies"] == 3599
        and not any(counts.values())
        and replay == {"matching_prefix": 3599, "first_change": None}
    )
    photo = read(folder / "pictured.json")
    evidence = folder / "evidence"

    def panels(ref):
        path = evidence / (str(ref["frame"]) + ".jpg")
        assert (
            sha256(path.read_bytes()).hexdigest() == ref["image"]
            and ref["seconds"] == ref["frame"] / 20
        )
        with Image.open(path) as im:
            assert im.size == (840, 850)
            return panel_readings(im.crop((0, 86, 840, 145)), digits)

    def matching(values):
        return (
            values[0]
            if len(values) == 2 and values[0] is not None and values[0] == values[1]
            else None
        )

    for role, key in (("six_minutes", "six_minute_score"), ("finish", "finish_score")):
        ref = photo[role]
        values = panels(ref)
        assert values == ref["panels"]
        point = matching(values)
        if ref["method"] == "BEST between equal printed SCORE and BEST readings":
            left, right = ref["support"]
            assert (
                left["frame"] < ref["frame"] < right["frame"]
                and matching(panels(left)) == matching(panels(right)) == values[1]
            )
            point = values[1]
        elif ref["method"] == "BEST and the last acknowledged scoring slide":
            support = {s["frame"]: matching(panels(s)) for s in ref["support"]}
            prior = corroborated_merge(by_frame, ref["frame"], values[1], support.get)
            assert prior is not None and prior in support
            point = values[1]
        assert point == ref["score"] == result[key]
    for kind, ref in photo["first_messages"].items():
        initial = ref["frame"]
        for tick in (initial, initial + 1):
            shot = next(f for f in ref["surrounding_pictures"] if f["frame"] == tick)
            path = evidence / f"{tick}.jpg"
            assert sha256(path.read_bytes()).hexdigest() == shot["image"]
            with Image.open(path) as im:
                assert label(im, letters) == kind
        assert result["messages"][kind]["frame"] == initial
    assert set(result["messages"]) == set(photo["first_messages"])
    decision = (
        "win"
        if "win" in result["messages"]
        else "loss"
        if "loss" in result["messages"]
        else "unconfirmed"
    )
    assert decision == result["terminal"]
    return result


def verify():
    ids = read(HERE / "sources.json")
    letters, digits = models(), templates()
    games = {key: case(HERE / key, ids, letters, digits) for key in ids["cases"]}
    assert (
        games["comparison"]["seed"] == 3685263575
        and games["fresh"]["seed"] != 3685263575
    )
    return games


if __name__ == "__main__":
    for arm, r in verify().items():
        print(
            arm,
            r["terminal"],
            r["finish_score"],
            r["applied"],
            r["all_action_replay"]["matching_prefix"],
        )
