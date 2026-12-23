"""Recheck a one-second escape when the racer would immediately steer back into orange.

This source is appended to the selected agent after the shared pictured-route solver.
"""

_base_race_action = race_action


def escape_reply_keys(action, cadence):
    if action.tool == "skip":
        return [[] for _ in range(cadence)]
    if action.tool != "sequence":
        return None
    result = []
    for step in action.params["steps"]:
        keys = step["keys"]
        if keys not in KEYS:
            return None
        duration = step["duration_frames"] or cadence - len(result)
        result.extend([keys] * min(duration, cadence - len(result)))
    return result + [[] for _ in range(cadence - len(result))]


def escape_reply(obs, scroll, earlier_marks, ordinary, pending):
    cadence = obs.info["grid_frames"]
    selected = escape_reply_keys(ordinary, cadence)
    if selected is None:
        return None
    last = selected[-1]
    reversal = selected[:3] == [[], [], []] and last in (KEYS[1], KEYS[2])
    if pending is None and not reversal:
        return None
    queue = [accepted(obs.program, t) for t in range(obs.frame, obs.frame + cadence)]
    if any(keys not in KEYS for keys in queue):
        return None
    follow = pending == (obs.frame, queue) and (obs.last_action or {}).get("ok")
    if not follow and not (
        reversal
        and queue[:3] == [[], [], []]
        and (queue[3], last) in ((KEYS[1], KEYS[2]), (KEYS[2], KEYS[1]))
    ):
        return None
    motion = road_shift(earlier_marks, scroll.squares, cadence, 256)
    if not motion or motion[0] <= 0 or motion[1] < 2:
        return None
    image = track_image(obs.image)
    if image is None:
        return None
    colors = race_colors(image)
    car = track_player(colors.car, colors.filled)
    stripe = scoring_stripe_center(colors.line)
    if car is None or stripe is None:
        return None
    if not follow:
        outward_x, _ = translate(car[0], car[1], KEYS.index(queue[-1]))
        if car[2] != 1 or abs(outward_x - stripe) <= abs(car[0] - stripe):
            return None
    mask = confirmed_road_edges(colors.hazards, colors.mixed)
    clear = lru_cache(maxsize=None)(projected_clearance(mask, motion[0]))
    x, y = car[:2]
    for tick, keys in enumerate(queue + selected, 1):
        x, y = translate(x, y, KEYS.index(keys))
        if not clear(x, y, tick):
            if tick <= cadence:
                return None
            break
    else:
        return None
    route = longest(clear, car, queue, stripe)
    if route["clear_ticks"] != HORIZON:
        return None
    replacement = [KEYS[n] for n in route["path"][cadence : 2 * cadence]]
    if not follow:
        scroll.escape_pending = (obs.frame + cadence, replacement)
    from gga.protocol import Action

    return (
        Action("sequence", {"steps": race_key_steps(replacement)})
        if any(replacement)
        else Action("skip", {})
    )


def race_action(obs, scroll=None, *, require_match=False):
    if scroll is None:
        return _base_race_action(obs, scroll, require_match=require_match)
    previous, marks = scroll.frame, scroll.squares
    pending = getattr(scroll, "escape_pending", None)
    scroll.escape_pending = None
    ordinary = _base_race_action(obs, scroll, require_match=require_match)
    if (
        ordinary is None
        or obs.info.get("grid_frames") != 4
        or obs.info.get("fps") != 20
        or previous != obs.frame - 4
        or scroll.frame != obs.frame
    ):
        return ordinary
    return escape_reply(obs, scroll, marks, ordinary, pending) or ordinary
