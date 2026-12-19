"""Measure the two fresh, equal-duration practices from original frames and action receipts."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl
from PIL import Image
from routes import accepted
from verify import counters, read_picture

HERE = Path(__file__).resolve().parent


def data(folder, notebook, agent):
    with gzip.open(folder / "run.json.gz") as source:
        game = json.load(source)
    info = game["practice"]
    (official,) = game["official"]
    assert (
        game["served"] == info["notebook_sha256"] == notebook
        and info["source_sha256"] == agent
    )
    assert (
        info["game"] == official["game_id"] == "blarglike"
        and info["practice_date"] == "2026-04-17"
    )
    assert (
        info["game_s"] == official["elapsed_s"] == 220
        and info["seed"] == official["seed"]
    )
    assert official["status"] == "ok" and official["score"] == info["raw_score"]
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [
        info["gateway_row"]
    ]
    rows = {r["frame"]: r for r in game["turns"]}
    assert (
        len(rows)
        == info["steps"]
        == len(game["turns"])
        == official["steps"]
        == official["cadence_stats"]["replies"]
    )
    grid = set(range(4, 4400, 4))
    assert not rows.keys() - grid and info["decision_grid"]["unobserved_points"] == len(
        grid - rows.keys()
    )
    return rows, dict(
        steps=len(rows),
        missing=sorted(grid - rows.keys()),
        official_action_errors=official["action_errors"],
        refused=info["refused"],
        dropped=info["dropped"],
        agent_errors=info["agent_errors"],
        seed=info["seed"],
        raw_score=info["raw_score"],
        gateway_score=info["gateway_row"]["score"],
        pictured_peak=info["practice_score"]["value"],
    )


def photo(folder, row):
    file = folder / "pictures" / (row["image_sha256"] + ".jpg")
    assert sha256(file.read_bytes()).hexdigest() == row["image_sha256"]
    board, hud = read_picture(file)
    assert (board, hud) == (row["maze_tiles"], row["hud"])
    return board, hud


def compare():
    ids = json.loads((HERE / "identity.json").read_bytes())
    trial_folder, base_folder = HERE / "short-trial", HERE / "short-selected"
    trial, tinfo = data(trial_folder, ids["candidate"], ids["candidate_agent"])
    base, binfo = data(base_folder, ids["selected"], ids["selected_agent"])
    assert tinfo["seed"] == binfo["seed"]
    recovered = {}
    for identity in ("candidate", "selected"):
        trace = json.loads((HERE / f"short-replay-{identity}.json").read_bytes())
        assert trace["notebook"] == ids[identity]
        assert trace["first_difference"] is None and trace["matched"] == len(trial)
        recovered[identity] = trace
    proposals = json.loads((trial_folder / "batteries.json").read_bytes())
    examined = recovered["selected"]["offers_examined"]
    assert recovered["candidate"]["offers_examined"] == examined
    assert [e["frame"] for e in proposals] == [e["frame"] for e in examined]
    for event, observed in zip(proposals, examined, strict=True):
        f = event["frame"]
        row = trial[f]
        board, hud = photo(trial_folder, row)
        assert hud["floor"] == event["floor"] and board.index("@") == event["player"]
        assert (
            event["ordinary"] == observed["ordinary_fallback"]
            and event["proposed"] == observed["trial_fallback"]
        )
        assert (
            observed["recorded"]
            == observed["replayed"]
            == row["params"]
            == event["issued"]
        )
        assert row["tool"] == "press_key" and accepted(trial[f + 4], row)
    first = None
    for f in sorted(trial.keys() | base.keys()):
        a, b = base.get(f), trial.get(f)
        if a is None or b is None:
            first = dict(
                frame=f,
                seconds=f / 20,
                selected_received=a is not None,
                trial_received=b is not None,
            )
            break
        if any(a[k] != b[k] for k in ("image_sha256", "tool", "params")):
            first = dict(
                frame=f,
                seconds=f / 20,
                identical_picture=a["image_sha256"] == b["image_sha256"],
                selected_action=[a["tool"], a["params"]],
                trial_action=[b["tool"], b["params"]],
            )
            break

    def peak(folder, rows, receipt):
        row = max(
            (r for r in rows.values() if r.get("hud")), key=lambda r: r["hud"]["score"]
        )
        image = folder / "pictures" / (row["image_sha256"] + ".jpg")
        assert sha256(image.read_bytes()).hexdigest() == row["image_sha256"]
        with Image.open(image) as source:
            hud = counters(source.convert("RGB"))
        assert (
            hud == row["hud"]
            and hud["score"]
            == receipt["pictured_peak"]
            == hud["floor"] * hud["nutrients"]
        )
        return dict(
            frame=row["frame"],
            seconds=row["seconds"],
            hud=hud,
            picture=row["image_sha256"],
        )

    return dict(
        date="2026-04-17",
        game_seconds=220,
        selected_receipt=binfo,
        trial_receipt=tinfo,
        first_difference_between_live_runs=first,
        selected_peak=peak(base_folder, base, binfo),
        trial_peak=peak(trial_folder, trial, tinfo),
        matching_replies_on_actual_trial_inputs=len(trial),
        fallback_proposals=examined,
    )


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
