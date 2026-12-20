"""Compare the first two fresh games, including visible row clears and delivered inputs."""

import json
from pathlib import Path
from statistics import median, quantiles
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check import first_change, game


def check():
    identity = json.loads((HERE / "identity.json").read_bytes())
    setting = json.loads((HERE.parent / "protocol.json").read_bytes())["settings"][
        "fresh"
    ]
    setting["day"] = "2026-12-26"
    rows, frames = {}, {}
    for role in ("previous", "candidate"):
        recording = HERE / ("live-" + role + ".tar.xz")
        row, details = game(setting, role, recording, identity, 180)
        rows[role], frames[role] = row, details
        responses = [t["relay_ms"] for t in details[0].values()]
        row["gateway_reply_median_ms"] = median(responses)
        row["gateway_reply_p95_ms"] = round(
            quantiles(responses, n=100, method="inclusive")[94], 3
        )
    old, new = rows.values()
    assert old["opening"] == new["opening"] and old["seed"] == new["seed"]
    delivery = all(
        r["scheduled"] == 899 and r["control_delivery_passed"] for r in rows.values()
    )
    survival = not new["game_over"] or bool(
        old["game_over"] and new["game_over"]["frame"] >= old["game_over"]["frame"]
    )
    outcomes = dict(
        full_delivery=delivery, rows=new["rows"] >= old["rows"], survival=survival
    )
    return dict(
        games=rows,
        first_change=first_change(frames["previous"], frames["candidate"]),
        criteria=outcomes,
        live_passed=all(outcomes.values()),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
