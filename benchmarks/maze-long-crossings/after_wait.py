"""Find the first pictured turn that spent the charge available when a remembered route paused."""

import gzip
import json

from measure import HERE, accepted, action, game, read_controls
from verify import available, first_moves


def earlier_finish(rows, plan, frame):
    matches = []
    for i, p in enumerate(plan[:-1]):
        if p["key"] in (None, "skip") or action(rows[p["frame"]]) == action(
            rows[frame]
        ):
            continue
        same = 0
        for j in range(i + 1):
            step = plan[i - j]
            earlier, now = rows[step["frame"]], rows.get(frame - 4 * j)
            if (
                now is None
                or earlier["maze_tiles"] != now.get("maze_tiles")
                or not now.get("hud")
            ):
                break
            hud = now["hud"]
            if (hud["floor"], hud["battery"], hud["nutrients"]) != (
                step["floor"],
                step["charge"],
                step["food"],
            ):
                break
            if j and (
                action(earlier) != action(now)
                or not accepted(rows[frame - 4 * j + 4], now)
            ):
                break
            same += 1
        if same < 2:
            continue
        suffix = plan[i:]
        assert all(
            accepted(rows[b["frame"]], rows[a["frame"]])
            for a, b in zip(suffix, suffix[1:])
        )
        matches.append(
            dict(
                source_frame=p["frame"],
                matching_pictured_states=same,
                matched_prior_controls=same - 1,
                earlier_controls=[s["key"] for s in suffix[:-1]],
                earlier_exit=rows[suffix[-1]["frame"]]["hud"],
                projected_exit=suffix[-1]["charge"],
            )
        )
    return matches


def study():
    folder = HERE / "april"
    rows = {
        r["frame"]: r
        for r in json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))[
            "turns"
        ]
    }
    initial = game("april", folder, read_controls("april"))
    plans = {
        e["frame"]: e["plan"]
        for e in json.loads((folder / "harvest.json").read_bytes())
        if e["kind"] == "begin"
    }
    cases = []
    for floor in (6, 8):
        route = next(
            r
            for r in initial["routes"]
            if r["floor"] == floor and r["steps"] > 32 and r.get("observed_crossing")
        )
        delta = route["first_difference"]
        f = delta["frame"]
        assert delta["source_action"][0] == "press_key" and delta["actual_action"] == [
            "skip",
            {},
        ]
        assert (
            delta["same_board"]
            and route["matched_observations"]
            in route["earlier_unmoved_consecutive_arrows"]
        )
        target = route["projected_exit"]
        end = route["observed_crossing"]["exit_frame"]
        at_pause = rows[f]
        goal_food = plans[route["frame"]][-1]["food"]
        later = rows[end]
        start = rows[route["frame"]]
        trace = []
        lost = None
        for t in range(f, end, 4):
            r = rows[t]
            assert accepted(rows[t + 4], r) and r["hud"]["floor"] == floor
            cells = r["maze_tiles"]
            charge = r["hud"]["battery"]
            reach = available(cells, charge)
            if reach < target:
                lost = t
                break
            key = r["params"].get("key")
            choices = first_moves(cells, charge)
            if key and key in choices and choices[key] < target:
                trace.append(
                    dict(
                        frame=t,
                        picture=r["image_sha256"],
                        charge=charge,
                        nutrients=r["hud"]["nutrients"],
                        actual=key,
                        stationary_exit_by_first_move=choices,
                    )
                )
        result = dict(
            floor=floor,
            start=route["frame"],
            start_charge=start["hud"]["battery"],
            advertised_charge=target,
            pause=f,
            source_action=delta["source_action"],
            pause_action=action(at_pause),
            pause_charge=at_pause["hud"]["battery"],
            nutrients_at_pause=at_pause["hud"]["nutrients"],
            nutrients_promised=goal_food,
            nutrients_at_exit=later["hud"]["nutrients"],
            stationary_exit_at_pause=available(
                at_pause["maze_tiles"], at_pause["hud"]["battery"]
            ),
            first_observed_lower_budget=lost,
            first_move_below_budget=trace[0] if trace else None,
            actual_exit=later["hud"]["battery"],
            exit_frame=end,
        )
        assert goal_food == at_pause["hud"]["nutrients"] == later["hud"]["nutrients"]
        if trace:
            result["earlier_finishes_from_same_picture"] = earlier_finish(
                rows, plans[route["frame"]], trace[0]["frame"]
            )
        cases.append(result)
    return cases


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
