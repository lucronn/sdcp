"""Verify the side looks and both clocks from the original logged maze pictures."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import ulp
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from distant_step import compare, journal
from survey_review import command, photo
from survey_route import trace
from win_card import check as result_card


def read(path):
    return json.loads(path.read_bytes())


def floor_runs(game, jpeg, key, pitch):
    with photo(game, jpeg) as original:
        if original.size != (1000, 760):
            raise ValueError("This optical measurement requires the original 1000 by 760 camera")
        lower = np.asarray(original.crop((200, 380, 800, 680)), dtype=np.int16)
    floor = np.all(abs(lower[1:] - 220) <= 17, axis=2)
    heights = np.where(floor.any(axis=0), floor.argmax(axis=0) + 1, 300)
    visible = heights < 300 / max(1.4, 1.4 * pitch)
    oriented = visible if key == "a" else visible[::-1]
    boundaries = np.flatnonzero(np.diff(oriented, prepend=False, append=False))
    return ([(int(left), int(right)) for left, right in zip(boundaries[::2], boundaries[1::2])],
            bool(np.all(visible[255:346])), heights[298:303], lower[0, 298:303])


def overlap(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def probe_trace(source, notebook, game, packets, turns):
    sys.path.insert(0, str(source))
    from corridor import MazeSurvey
    explore = MazeSurvey.explore
    index = {row["frame"]: n for n, row in enumerate(turns)}
    probes = []
    pending = None

    def observe(survey, obs, sight):
        nonlocal pending
        before = survey.side_floor_probe
        edge = survey.edge(survey.facing)
        action = explore(survey, obs, sight)
        after = survey.side_floor_probe
        n = index[obs.frame]
        jpeg = turns[n]["image_sha256"]
        if before is not None:
            key, previous, duration, final = before
            if pending is None or pending["key"] != key:
                raise ValueError("Missing photographed start of a lateral look")
            spans, central_clear, heights, colors = floor_runs(game, jpeg, key, survey.pitch)
            original = pending["original_floor"]
            current = max(spans, key=lambda span: overlap(original, span), default=(0, 0))
            shared = overlap(original, current)
            gain = current[1] - original[1] if shared else None
            start = index[pending["start_frame"]]
            receipts = [t["previous"] for t in turns[start+1:n+1] if t["previous"].get("tool") == "sequence"]
            acknowledged = any(r.get("ok") is True and not r.get("dropped") and not r.get("replaced")
                               and pending["start_frame"] < r["run_frame"] <= obs.frame for r in receipts)
            released = not packets[n]["held"].get("keys")
            cleared = after is None and edge not in survey.closed and central_clear
            pending.update(end_frame=obs.frame, end_jpeg=jpeg, new_floor=current, overlap_px=shared,
                           advance_px=gain, central_clear=central_clear, acknowledged=acknowledged,
                           released=released, continued=after is not None, cleared=cleared,
                           next_control=command(turns[n]))
            if cleared and command(turns[n]) and command(turns[n])[0] == "w":
                later = next((i for i in range(n+1, len(turns)) if turns[i]["tool"] != "skip"), None)
                if later is not None:
                    later_jpeg = turns[later]["image_sha256"]
                    _, _, new_heights, new_colors = floor_runs(game, later_jpeg, key, survey.pitch)
                    ack = turns[n+1]["previous"]
                    pending["forward"] = {"frame": turns[later]["frame"], "jpeg": later_jpeg,
                                          "acknowledged": ack.get("tool") == "sequence" and ack.get("ok") is True
                                          and not ack.get("dropped") and not ack.get("replaced"),
                                          "min_wall_growth_px": int(min(new_heights-heights)),
                                          "max_color_change": int(np.max(abs(new_colors-colors)))}
            pending = None
        if after is not None:
            key, span, duration, final = after
            spans, central_clear, _, _ = floor_runs(game, jpeg, key, survey.pitch)
            estimated = tuple(round(x * 600 / 41) for x in span)
            original = max(spans, key=lambda pair: overlap(estimated, pair), default=(0, 0))
            pending = {"start_frame": obs.frame, "start_jpeg": jpeg, "key": key, "held_frames": duration,
                       "second_pulse": final, "sample_span": span, "original_floor": original,
                       "initial_center_clear": central_clear}
            probes.append(pending)
        return action

    with patch.object(MazeSurvey, "explore", observe):
        route = trace(source, notebook, game)
    return probes, route


def score(game, ocr):
    practice = read(game/"practice.json")
    original, = read(game/"gga_run_details.json")["per_game_results"]
    row, = pl.read_parquet(game/"submission.parquet").to_dicts()
    if row != practice["gateway_row"] or row["score"] != original["normalized_score"]:
        raise ValueError("Organizer score and saved Parquet disagree")
    card = result_card(game, ocr)
    packets, turns, _, frames = journal(game)
    when = card["first_of_three_result_frames"]
    return {"notebook": practice["notebook_sha256"], "seed": practice["seed"],
            "opening": frames[min(frames)], "decisions": len(turns),
            "game_seconds": practice["game_s"], "accepted": original["cadence_stats"]["replies"]-practice["refused"],
            "missing": practice["decision_grid"]["unobserved_points"], "action_errors": original["action_errors"],
            "dropped": practice["dropped"], "refused": practice["refused"], "wall_cap": practice["wall_capped_s"],
            "organizer_status": original["status"], "replaced": original["cadence_stats"]["replaced"],
            "agent_errors": practice["agent_errors"], "saved_score": row["score"], "raw_score": practice["raw_score"],
            "card": card, "controls_after_card": sum(t["tool"]!="skip" and t["seconds"]>=when["seconds"]
                                                       for t in turns) if when else None}, packets, turns


def inspect(source, notebook, old, new, ocr):
    pins = read(HERE/"builds.json")
    baseline, _, _ = score(old, ocr)
    trial, packets, turns = score(new, ocr)
    if (baseline["notebook"] != pins["release"]["notebook"] or trial["notebook"] != pins["trial"]["notebook"]
            or sha256(notebook.read_bytes()).hexdigest() != trial["notebook"]):
        raise ValueError("Camera or candidate differs from the registered builds")
    looks, route = probe_trace(source, notebook, new, packets, turns)
    native = read(new.parent / (new.name + "-route.json"))
    comparable = route.copy()
    # Projection fits use platform linear algebra. Only the final rounding of these
    # three floating diagnostics can differ. All controls, positions and images stay exact.
    for field in ("pictured_initial_opening_width", "corridor_width_from_wall_planes", "last_speed"):
        actual, recorded = comparable.get(field), native.get(field)
        if (isinstance(actual, float) and isinstance(recorded, float)
                and abs(actual-recorded) <= 4*max(ulp(actual), ulp(recorded))):
            comparable[field] = recorded
    if comparable != native:
        raise ValueError("Full source replay differs from the native worker's route")
    return {"baseline":baseline, "trial":trial, "same_opening":baseline["opening"] == trial["opening"],
            "comparison":compare(old, new), "original_moves_reproduced":route["matching_decisions"],
            "estimated_positions":route["distinct_estimated_positions"], "accepted_walks":route["accepted_forward_intervals"],
            "side_pulses": looks}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "notebook", "old", "new", "ocr", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    a = cli.parse_args()
    record = inspect(a.source, a.notebook, a.old, a.new, a.ocr)
    a.output.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
