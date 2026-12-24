"""Compare accepted control clocks in the four-game circuit and three single-game repeats."""

import json
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

from roster import read, read_circuit

ORDER = ("release-first", "kaggle", "release-again")


def compare(left, right):
    assert list(left) == list(right)
    changes = []
    for tick in list(left)[1:]:
        a = left[tick]["previous"]
        b = right[tick]["previous"]
        if (a["tool"], a["run_frame"], a["received_frame"]) != (
            b["tool"],
            b["run_frame"],
            b["received_frame"],
        ):
            changes.append(
                {
                    "decision": tick - 4,
                    "left_tool": a["tool"],
                    "right_tool": b["tool"],
                    "left_run_frame": a["run_frame"],
                    "right_run_frame": b["run_frame"],
                    "left_received_frame": a["received_frame"],
                    "right_received_frame": b["received_frame"],
                }
            )
    return {
        "decisions": len(left),
        "matching_controls": sum(
            (row["tool"], row["params"]) == (right[t]["tool"], right[t]["params"])
            for t, row in left.items()
        ),
        "matching_decision_pictures": sum(
            row["image_sha256"] == right[t]["image_sha256"] for t, row in left.items()
        ),
        "acknowledgments_compared": len(left) - 1,
        "matching_acknowledgments": len(left) - 1 - len(changes),
        "different_receipts": changes,
    }


def single(folder, notebook, seed):
    practice = read(folder / "practice.json")
    (game,) = read(folder / "gga_run_details.json")["per_game_results"]
    assert practice["notebook_sha256"] == notebook and practice["game"] == "blarglike"
    assert (
        practice["seed"] == game["seed"] == seed
        and practice["practice_date"] == "2026-07-23"
    )
    assert practice["game_s"] == game["elapsed_s"] == 30 and game["status"] == "ok"
    assert not any(practice[k] for k in ("agent_errors", "dropped", "refused"))
    assert (
        not game["action_errors"]
        and not game["dropped"]
        and game["picture_stats"]["drawn"] == 600
    )
    assert not any(
        game["cadence_stats"][k]
        for k in ("dropped", "replaced", "refused", "relaunches", "reloads")
    )
    turns = [
        json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()
    ]
    packets = read(folder / "pictures.json")
    assert (
        [t["frame"] for t in turns]
        == [p["frame"] for p in packets]
        == list(range(4, 597, 4))
    )
    assert all(
        t["image_sha256"] == p["image"] == p["recent"][-1][1]
        for t, p in zip(turns, packets)
    )
    frames = [(round(s * 20), k) for p in packets for s, k in p["recent"]]
    assert [n for n, _ in frames] == list(range(1, 597))
    for key in {key for _, key in frames}:
        assert (
            sha256((folder / "pictures" / (key + ".jpg")).read_bytes()).hexdigest()
            == key
        )
    for before, after in pairwise(turns):
        ack = after["previous"]
        assert (
            ack["ok"] is True
            and ack["tool"] == before["tool"]
            and ack["frame"] == after["frame"]
        )
        assert (
            before["frame"]
            < ack["run_frame"]
            <= ack["received_frame"]
            <= after["frame"]
        )
        assert not any(ack.get(k) for k in ("error", "notice", "replaced", "dropped"))
    score = practice["practice_score"]
    hud = score["picture"]
    assert Path(hud["image"]).name == hud["image"]
    assert sha256((folder / hud["image"]).read_bytes()).hexdigest() == hud["sha256"]
    assert dict(frames)[hud["frame"]] == hud["sha256"] and hud["score"] == score["value"]
    summary = {
        "notebook": notebook,
        "seed": seed,
        "drawn": 600,
        "delivered": len(frames),
        "score": score["value"],
        "unit": score["unit"],
        "evidence": score["evidence"],
    }
    return {t["frame"]: t for t in turns}, frames, summary


def timing(root, release_digest, hosted):
    original = read_circuit(root / "mac-stock/experimental", release_digest)[
        "blarglike"
    ]
    pulled = read_circuit(root / "kaggle/returned-records", hosted["returned_sha256"])[
        "blarglike"
    ]
    assert (
        original[1]["clean"]
        and pulled[1]["clean"]
        and original[1]["seed"] == pulled[1]["seed"]
    )
    measured = {}
    for role in ORDER:
        digest = hosted["returned_sha256"] if role == "kaggle" else release_digest
        measured[role] = single(
            root / "receipt-repeats" / role, digest, original[1]["seed"]
        )
    pairs = {}
    for a, b in ((ORDER[0], ORDER[1]), (ORDER[1], ORDER[2]), (ORDER[0], ORDER[2])):
        left, right = measured[a], measured[b]
        pairs[f"{a} to {b}"] = {
            **compare(left[0], right[0]),
            "matching_delivered_pictures": sum(
                x == y for x, y in zip(left[1], right[1], strict=True)
            ),
        }
    return {
        "four_game_circuit": compare(original[0], pulled[0]),
        "single_games": {k: v[2] for k, v in measured.items()},
        "single_game_comparisons": pairs,
    }
