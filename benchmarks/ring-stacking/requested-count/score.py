"""Reconcile the organizer's 20 Hz pictures with the grid at which inputs took effect."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify import inspect_game


def sdk_clean(game, practice, seconds):
    render = game["render_stats"]
    cadence = game["cadence_stats"]
    return (
        game["status"] == "ok" and game["elapsed_s"] == seconds
        and game["steps"] == cadence["replies"] == practice["steps"]
        and game["picture_stats"]["drawn"] == seconds * 20
        and game["normalized_score"] == practice["gateway_row"]["score"]
        and game["score"] == practice["raw_score"]
        and not game["action_errors"] and not game["dropped"]
        and not any(cadence[k] for k in ("refused", "replaced", "dropped", "relaunches", "reloads"))
        and not any(render[k] for k in ("input_timeouts", "hangs", "reader_lost", "observer_failures",
                                      "relaunch_reasons", "wall_capped_s"))
        and not any(practice[k] for k in ("agent_errors", "refused", "dropped"))
    )


def check_clock(card, record, seconds):
    turns = record["turns"]
    photos = record["photos"]
    card["stale_decisions"] = [t["frame"] for t in turns if t["image_sha256"] != photos.get(t["frame"])]
    camera_ok = all(
        turn["seconds"] == cam["seconds"] == turn["frame"] / 20
        and (turn["grid_frames"], turn["fps"]) == (4, 20)
        and [s for s, _ in cam["recent"]] == [f / 20 for f in range(turn["frame"] - 3, turn["frame"] + 1)]
        for turn, cam in zip(turns, record["cameras"], strict=True)
    )
    card["sdk_clean"] = sdk_clean(record["official"], record["practice"], seconds)
    card["input_timeouts"] = record["official"]["render_stats"]["input_timeouts"]
    card["missing_receipts"] = [t["frame"] for t in turns[:-1] if t["frame"] not in record["receipts"]]
    card["complete_schedule"] = (card["complete_schedule"] and camera_ok and not card["stale_decisions"]
                                 and card["sdk_clean"]
                                 and not turns[0].get("previous") and not card["missing_receipts"])


def check_setup(card, turns, timeline, receipts, count):
    """Each click needs its own plus, settled stack and timely one-ring change."""
    setup = card["setup"]
    clicks = card["clicks"]
    actions = [t["frame"] for t in turns if t["tool"] != "skip"]
    first_play = next((t["frame"] for t in turns if t["tool"] == "press_key"), None)
    before_play = first_play or max(timeline)
    valid = (
        len(clicks) == count - 3
        and [step["count"] for step in setup] == list(range(3, count + 1))
        and timeline.get(1) == ((0, 0, 0), None)
        and before_play not in card["stale_decisions"] and timeline.get(before_play) == ((0,) * count, None)
        and all(state[1] is None and not any(state[0]) for frame, state in timeline.items()
                if frame <= before_play and state)
    )
    for i, click in enumerate(clicks):
        frame = click["frame"]
        ack = receipts.get(frame, {})
        effect = ack.get("frame")
        next_action = next((f for f in actions if f > frame), max(timeline))
        change = setup[i + 1] if i + 1 < len(setup) else None
        seen = change["frame"] if change else None
        prior = timeline.get(frame)
        verified = (
            click["pictured_plus"] and frame < before_play and prior == ((0,) * (3 + i), None)
            and frame not in card["stale_decisions"] and next_action not in card["stale_decisions"]
            and effect is not None and seen is not None and effect < seen <= min(effect + 20, next_action)
            and timeline[seen] == timeline.get(next_action) == ((0,) * (4 + i), None)
        )
        click.update(before=len(prior[0]) if prior else None, receipt=ack, first_seen=seen, next_action=next_action,
                     first_photo=change["photo"] if change else None, confirmed=verified)
        valid = valid and verified
    return valid


def check_moves(card, timeline, lifts):
    # Follow airborne rings through any changes of selected peg. All other rings must stay put.
    resting = airborne = None
    for frame, state in timeline.items():
        if state is None:
            continue
        pos, air = state
        if air is None:
            resting, airborne = pos, None
            continue
        if (resting is None or len(resting) != len(pos)
                or (airborne is None and pos != resting)
                or (airborne is not None and air != airborne)
                or any(p != resting[i] for i, p in enumerate(pos) if i != air)
                or resting[air] in resting[:air]):
            card["unverified"].append({"frame": frame, "reason": "inconsistent lifted ring"})
            break
        airborne = air

    for drop in card["transfers"] + card["same_peg_returns"]:
        lift = drop["lift"]
        if (not lift or lift["command"] is None or drop["drop_delivered"] is None
                or not lift["command"] < lift["frame"] <= drop["drop_delivered"] < drop["frame"]):
            drop["verified" if "verified" in drop else "legal_and_delivered"] = False
            card["unverified"].append({"frame": drop["frame"], "reason": "missing or late Space input"})
    card["lifts"] = lifts
    return (not card["unverified"] and len(lifts) == card["game_drops"]
            and card["space_presses"] == card["credited_lifts_and_drops"] == 2 * card["game_drops"])


def score(folder: Path, case: str, notebook: str, settings: tuple):
    seconds, count, _, _ = settings
    card, record = inspect_game(folder, case, notebook, settings=settings)
    photos, turns = record["photos"], record["turns"]
    timeline = {f: record["states"][photos[f]] for f in sorted(photos)}
    check_clock(card, record, seconds)
    card["requested_count"] = count
    card["setup_verified"] = check_setup(card, turns, timeline, record["receipts"], count)
    card["moves_verified"] = check_moves(card, timeline, record["lifts"])
    card["delivered_controls_allowed"] &= turns[-1]["tool"] == "skip"
    last = max(timeline)
    card.update(last_frame=last, last_photo=photos[last], finishing_count=None, finished_stack=None)
    final = timeline[last]
    if final and final[1] is None and all(p == 2 for p in final[0]):
        first = next(f for f in timeline if timeline[f] == final)
        card["finishing_count"] = len(final[0])
        card["finished_stack"] = dict(count=len(final[0]), frame=first, seconds=first / 20, photo=photos[first])

    reasons = []
    if not card["complete_schedule"]:
        reasons.append("incomplete camera, receipt schedule or organizer errors")
    if not card["delivered_controls_allowed"]:
        reasons.append("unexpected or unacknowledged control")
    if not card["setup_verified"]:
        reasons.append(f"setup did not confirm each increase to {count} rings before play")
    if not card["moves_verified"]:
        reasons.append("unverified lift, drop or Space command")
    if card["finishing_count"] != count or card["final_frames"] < 2:
        reasons.append(f"no confirmed {count}-ring finish on the rightmost peg")
    if len(card["transfers"]) != card["minimum_drops"]:
        reasons.append(f"expected {card['minimum_drops']} transfers, observed {len(card['transfers'])}")
    card["completed"] = card["completed"] and not reasons
    if card["same_peg_returns"]:
        reasons.append("extra same-peg drops")
    card["minimum_met"] = card["completed"] and not card["same_peg_returns"]
    card["reasons"] = reasons
    return card
