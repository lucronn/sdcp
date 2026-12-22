"""Score the stock maze camera feeds and compare both orders on a single Linux host."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from clock import arm, count_route_matches, read

CONFIG = read(HERE / "protocol.json")


def results(root, source):
    sys.path.insert(0, str(source))
    pictures = root / "pictures"
    seen = set()
    arms, traces = {}, {}
    for name in [*CONFIG["order"], "xvfb-full"]:
        folder = root / name
        if not (folder / "run.json").is_file():
            continue
        short = name != "xvfb-full"
        duration = CONFIG["seconds"] if short else 600
        item, rows, info = arm(folder, pictures, seen, duration, CONFIG)
        (game,) = read(folder / "gga_run_details.json")["per_game_results"]
        assert (
            info["date"] == CONFIG["date"]
            and info["salt"] == CONFIG["salt"]
            and info["role"] == "live"
        )
        headless = game["render_stats"]["headless"]
        assert headless is name.startswith("headless")
        item["headless"] = headless
        item["wall_capped_s"] = game["render_stats"]["wall_capped_s"]
        if not short:
            cadence, render = game["cadence_stats"], game["render_stats"]
            item["full_delivery"] = bool(
                game["status"] == "ok"
                and render["game_s"] == 600
                and item["frames_drawn"] == 12000
                and len(rows) == game["steps"] == cadence["replies"]
                and len(rows) >= 0.99 * 2999
                and not game["action_errors"]
                and not game["dropped"]
                and not any(
                    cadence[k]
                    for k in ("refused", "replaced", "dropped", "relaunches", "reloads")
                )
                and not any(
                    render.get(k) for k in ("wall_capped_s", "input_timeouts", "hangs")
                )
                and all(
                    v["ok"]
                    for v in map(
                        json.loads,
                        (folder / "callback.jsonl").read_bytes().splitlines(),
                    )
                )
                and not any((row.get("meta") or {}).get("error") for row in rows)
                and all((row["previous"] or {}).get("ok") is True for row in rows[1:])
            )
        arms[name], traces[name] = item, rows
    assert seen == {p.stem for p in pictures.glob("*.jpg")}
    pairs = []
    for index in (1, 2):
        h, x = f"headless-{index}", f"xvfb-{index}"
        if h not in arms or x not in arms:
            pairs.append(
                {
                    "comparable": False,
                    "speed_pass": False,
                    "reason": "missing completed game",
                }
            )
            continue
        a, b = arms[h], arms[x]
        match = count_route_matches(traces[h], traces[x])
        comparable = bool(
            a["clean"]
            and b["clean"]
            and a["frames_drawn"] == b["frames_drawn"] == 600
            and a["seed"] == b["seed"]
            and match["controls"] == match["held_states"] == 149
            and a["pictured_peak"]
            and a["pictured_peak"] == b["pictured_peak"]
        )
        gain = 1 - b["episode_wall_s"] / a["episode_wall_s"]
        pairs.append(
            {
                "matched": match,
                "comparable": comparable,
                "seconds_saved": round(a["episode_wall_s"] - b["episode_wall_s"], 3),
                "fraction_saved": round(gain, 6),
                "speed_pass": comparable and gain >= CONFIG["minimum_savings_fraction"],
            }
        )
    full = all(pair["speed_pass"] for pair in pairs) and all(
        arms[f"xvfb-{i}"]["episode_wall_s"] <= CONFIG["full_trial_max_wall_s"]
        for i in (1, 2)
    )
    return {
        "machine": read(root / "machine.json"),
        "games": arms,
        "pairs": pairs,
        "full_trigger": full,
    }
