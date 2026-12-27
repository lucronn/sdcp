"""Recheck a saved native game using the organizer replies and original camera frames."""
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from race import BASE, BENCH, HERE


def read(path):
    return json.loads(path.read_bytes())


def check_receipt(previous, turn):
    delivery = turn["previous"]
    return (
        delivery.get("ok") is True
        and delivery.get("tool") == previous["tool"]
        and delivery.get("frame") == turn["frame"]
        and previous["frame"] < delivery["run_frame"] <= delivery["received_frame"] <= turn["frame"]
        and not any(delivery.get(k) for k in ("error", "notice", "dropped", "replaced"))
    )


def read_road(folder, pictures, run, turns):
    from agent import track_image
    from race_score import RaceScores, read_race_score, read_racing_line

    scores = RaceScores()
    lines = Counter()
    cards = []
    prior = "menu"
    peak = run["peak"]["picture"]
    verified_peak = False
    decisions = {turn["frame"]: turn for turn in turns}
    for frame, packet in pictures.items():
        digest = packet["jpeg"]
        board = track_image((folder/"pictures"/(digest + ".jpg")).read_bytes())
        screen, points = read_race_score(board)
        line = read_racing_line(board) if screen == "racing" else None
        lines[line or screen] += 1
        scores.observe(frame, screen, points)
        if prior == "racing" and screen == "menu":
            cards.append({"frame": frame, "picture": digest, "points": points})
        if peak and frame == peak["frame"]:
            verified_peak = (digest, screen, points) == (peak["sha256"], peak["screen"], peak["score"])
        if frame in decisions:
            row = decisions[frame]
            assert (screen, points, line) == (row["race_screen"], row["race_score"], row["race_line"])
        prior = screen

    summary = scores.summary()
    return {
        "best": summary["best_visible"], "peak": scores.peak, "crashes": cards,
        "completed_scores": summary["completed_scores"], "stripe": dict(lines),
        "peak_picture_verified": verified_peak,
        "agrees_with_recorded_game": (
            verified_peak and summary["best_visible"] == run["peak"]["value"]
            and len(cards) == len(run["race"]["crash_scores"])
            and dict(lines) == run["race"]["stripe"]
        ),
    }


def audit(folder, run, kit, source, *, trial_dir=HERE):
    sys.path[:0] = [str(source), str(kit)]
    from kaggle_evaluation.core.relay import Client
    from practice_scores import practice_score

    game, role = run["game"], run["role"]
    package = {"selected": BASE, "trial": trial_dir}[role]
    notebook = read(package/"package.json")["notebook"]
    camera = run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    episode, = camera["episodes"](folder)
    practice = read(folder/"practice.json")
    native, = read(folder/"gga_run_details.json")["per_game_results"]
    assert episode[0] == game and run["notebook"] == notebook == practice["notebook_sha256"]
    assert run["seed"] == practice["seed"] == native["seed"]
    assert run["day"] == practice["practice_date"] and not practice.get("practice_seed_salt")
    assert not practice.get("practice_racing_layout")
    assert run["raw"] == native["score"] and run["organizer_output"] == practice["gateway_row"]
    assert run["peak"] == practice_score(practice)
    if photo := run["peak"].get("picture"):
        assert sha256((folder/photo["image"]).read_bytes()).hexdigest() == photo["sha256"]

    turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    frames = camera["verified_pictures"](folder, 20, partial(Client.serialize_request, None))
    seconds = 600 if game == "off_line" else 30
    expected = seconds * 20
    cadence = native["cadence_stats"]
    render = native["render_stats"]
    delivered = sum(check_receipt(old, new) for old, new in zip(turns, turns[1:]))
    actions = [[row["frame"], row["tool"], row["params"]] for row in turns]
    digest = sha256(json.dumps(actions, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert digest == run["actions_sha256"]
    reply = run["replay"]
    assert reply["notebook"] == notebook and reply["mode"] == "original"
    assert reply["status"] == "matched" and reply["matching_controls"] == reply["verified_requests"] == len(turns)
    complete = (
        [row["frame"] for row in turns] == list(range(4, expected, 4))
        and list(frames) == list(range(1, expected-3))
        and delivered == len(turns)-1 and native["picture_stats"]["drawn"] == expected
        and native["elapsed_s"] == seconds == run["seconds"]
        and practice["wall_capped_s"] is None and not render["input_timeouts"]
        and len(turns) == run["decisions"] == native["steps"] == cadence["replies"]
        and not any(cadence[key] for key in ("dropped", "replaced", "refused", "relaunches", "reloads"))
        and not native["action_errors"] and not native["dropped"]
    )
    result = {
        "game": game, "role": role, "notebook": notebook, "clean_clock": complete,
        "decisions": len(turns), "confirmed_receipts": delivered, "drawn": native["picture_stats"]["drawn"],
        "pictures_verified": len(frames), "native_replies": cadence["replies"],
        "input_timeouts": render["input_timeouts"], "actions_sha256": digest,
        "decision_images_sha256": sha256("".join(t["image_sha256"] for t in turns).encode()).hexdigest(),
    }
    if game == "off_line":
        result["race"] = read_road(folder, frames, run, turns)
    return result


if __name__ == "__main__":
    folder, record, kit, source = (Path(arg).resolve() for arg in sys.argv[1:])
    print(json.dumps(audit(folder, read(record), kit, source), indent=2))
