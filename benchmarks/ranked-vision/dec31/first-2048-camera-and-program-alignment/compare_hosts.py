"""Compare the same notebook making fresh decisions on two audited practice hosts."""

import argparse
from bisect import bisect_left
import json
from pathlib import Path
from statistics import median
from typing import NamedTuple

from PIL import Image, ImageChops, ImageStat

from judge_schedule import digest, read, save


def load_panel(folder):
    report = read(folder / "judge.json")
    audit = read(folder / "audit.json")
    if (audit["report_sha256"] != digest(folder / "judge.json")
            or audit["notebook_sha256"] != report["notebook_sha256"] or audit["games"] != 16):
        raise ValueError("The panel differs from its audit")
    return report, audit


def traces(root, game):
    directory = root / "games" / game
    if (directory / "retry").is_dir():
        directory = directory / "retry"
    path = directory / "turns.jsonl"
    turns = [json.loads(row) for row in path.read_bytes().splitlines()] if path.is_file() else []
    inputs = {}
    for before, after in zip(turns, turns[1:]):
        receipt = after["previous"]
        if (receipt.get("ok") is True and not receipt.get("dropped") and not receipt.get("error")
                and receipt["tool"] == before["tool"] and receipt.get("frame") == after["frame"]):
            inputs[after["frame"]] = (before["tool"], before["params"])
    return directory, turns, inputs


def match_frames(first, second):
    common = sorted(first.keys() & second.keys())
    different = [f for f in common if first[f] != second[f]]
    return dict(shared=len(common), exact=len(common) - len(different), first_only=len(first) - len(common),
                second_only=len(second) - len(common), first_different_frame=next(iter(different), None))


class DeliveryClock(NamedTuple):
    received_frame: int
    effect_frame: int
    run_frame: int


def delivery_clocks(trace):
    """Separate rendered arrival, counted arrival and the SDK's applied input grid."""
    _, turns, accepted = trace
    result = {}
    for before, after in zip(turns, turns[1:]):
        grid = after["frame"]
        if grid not in accepted:
            continue
        receipt = after["previous"]
        run, counted, effect = (receipt.get(k) for k in ("run_frame", "received_frame", "frame"))
        if (all(type(f) is int for f in (run, counted, effect)) and effect == grid
                and before["frame"] <= run <= counted < effect):
            result[grid] = DeliveryClock(counted, effect, run)
    return result


def delivery_timing(first, second):
    left, right = delivery_clocks(first), delivery_clocks(second)
    shared = first[2].keys() & second[2].keys()
    equal = {grid for grid in shared if first[2][grid] == second[2][grid]}
    timed = equal & left.keys() & right.keys()
    same_frame = {grid for grid in timed if left[grid].effect_frame == right[grid].effect_frame}
    return dict(shared_acknowledgements=len(shared), same_program=len(equal),
                same_program_with_both_clocks=len(timed), same_program_and_effective_frame=len(same_frame),
                same_program_and_received_frame=sum(left[grid].received_frame == right[grid].received_frame for grid in timed),
                same_program_and_rendered_arrival_frame=sum(left[grid].run_frame == right[grid].run_frame for grid in timed),
                timed_non_skip=sum(first[2][grid][0] != "skip" for grid in timed),
                same_effective_non_skip=sum(first[2][grid][0] != "skip" for grid in same_frame))


def adjacent_program_pairs(local, reference, grid_frames, exact):
    """Find the largest ordered set of equal programs one decision slot apart."""
    ends, end_nodes, nodes = [], [], []
    # On a common grid a one-slot pair cannot cross a fixed exact match.
    for frame in sorted(local.keys() - exact):
        # Descending targets prevent the same local event from extending its own chain.
        for target in (frame + grid_frames, frame - grid_frames):
            if target in exact or reference.get(target) != local[frame]:
                continue
            length = bisect_left(ends, target)
            if length < len(ends) and ends[length] == target:
                continue
            predecessor = end_nodes[length - 1] if length else None
            node = len(nodes)
            nodes.append((frame, target, predecessor))
            if length == len(ends):
                ends.append(target)
                end_nodes.append(node)
            else:
                ends[length] = target
                end_nodes[length] = node
    pairs = []
    node = end_nodes[-1] if end_nodes else None
    while node is not None:
        frame, target, node = nodes[node]
        pairs.append((frame, target))
    return pairs[::-1]


def active_input_alignment(local_trace, reference_trace):
    """Compare accepted non-skip programs by exact grid, then by an adjacent grid."""
    widths = {r["grid_frames"] for trace in (local_trace, reference_trace)
              for r in trace[1] if "grid_frames" in r}
    if len(widths) > 1 or any(type(n) is not int or n <= 0 for n in widths):
        raise ValueError("Action alignment requires the same positive decision-grid width on both hosts")
    width = next(iter(widths), None)
    programs, untimed = [], []
    for trace in (local_trace, reference_trace):
        clocks = delivery_clocks(trace)
        active = {f: program for f, program in trace[2].items() if program[0] != "skip"}
        timed = {f: program for f, program in active.items() if width and f in clocks
                 and (clocks[f].received_frame // width + 1) * width == f}
        programs.append(timed)
        untimed.append(len(active) - len(timed))
    local, reference = programs
    exact = {f for f, program in local.items() if reference.get(f) == program}
    nearby = adjacent_program_pairs(local, reference, width, exact) if width else []
    matched = len(exact) + len(nearby)
    counts = dict(local_active=len(local), reference_active=len(reference),
                  local_unusable_clock=untimed[0], reference_unusable_clock=untimed[1],
                  exact_grid=len(exact), local_one_grid_early=sum(f < g for f, g in nearby),
                  local_one_grid_late=sum(f > g for f, g in nearby),
                  unmatched_local=len(local) - matched, unmatched_reference=len(reference) - matched)
    return dict(grid_frames=width, counts=counts,
                shifted_programs=[dict(local_frame=f, reference_frame=g, tool=local[f][0], params=local[f][1])
                                  for f, g in nearby])


def compare_photos(a, b):
    directory_a, turns_a, _ = a
    directory_b, turns_b, _ = b
    pa, pb = ({t["frame"]: t["image_sha256"] for t in rows if t["seconds"] <= 12} for rows in (turns_a, turns_b))
    agreement = match_frames(pa, pb)
    total = 0.0
    for frame in pa.keys() & pb.keys():
        if pa[frame] == pb[frame]:
            continue
        name = f"{frame:05d}.jpg"
        with Image.open(directory_a / "opening" / name) as left, Image.open(directory_b / "opening" / name) as right:
            if left.size != right.size:
                raise ValueError("The compared camera viewports differ")
            difference = ImageChops.difference(left.convert("RGB"), right.convert("RGB"))
            total += sum(ImageStat.Stat(difference).mean) / 3
    agreement["mean_rgb_mae_0_to_255"] = total / agreement["shared"] if agreement["shared"] else None
    return agreement


def host_reading(row, turns):
    return dict(status=row["status"], game_seconds=row["game_seconds"], missed_slots=row["missed_slots"],
                decisions=len(turns), accepted=row["confirmed_input_receipts"], refused=row["refused"],
                dropped=row["dropped"], wall_capped_s=row["render"].get("wall_capped_s"), readings=row["readings"],
                browser=row["render"].get("browser"), renderer=row["render"].get("gl_renderer"),
                median_reply_ms=median(t["relay_ms"] for t in turns) if turns else None)


def compare(first, second, *, include_delivery_timing=False, align_active=False):
    left, left_audit = load_panel(first)
    right, right_audit = load_panel(second)
    fields = ("notebook_sha256", "registration_sha256", "practice_runner_sha256", "requested_game_seconds",
              "practice_date", "seed_salt", "organizer_commit")
    if (any(left[k] != right[k] for k in fields)
            or left_audit["camera_source_sha256"] != right_audit["camera_source_sha256"]):
        raise ValueError("The participant, referee or game conditions differ")
    games = []
    for lrow, rrow in zip(left["per_game"], right["per_game"], strict=True):
        name = lrow["game"]
        if name != rrow["game"] or lrow["seed"] != rrow["seed"]:
            raise ValueError("Game order or seeds differ")
        a, b = traces(first, name), traces(second, name)
        issued = [{t["frame"]: (t["tool"], t["params"]) for t in rows} for rows in (a[1], b[1])]
        labels = sorted(lrow["readings"].keys() | rrow["readings"].keys())
        deltas = {}
        for quantity in ("value", "normalized"):
            values = {}
            for label in labels:
                before, after = (row["readings"].get(label, {}).get(quantity) for row in (lrow, rrow))
                values[label] = after - before if before is not None and after is not None else None
            deltas[quantity] = values
        games.append(dict(game=name, seed=lrow["seed"], first=host_reading(lrow, a[1]), second=host_reading(rrow, b[1]),
                          raw_deltas=deltas["value"], normalized_deltas=deltas["normalized"], issued_actions=match_frames(*issued),
                          acknowledged_inputs=match_frames(a[2], b[2]), opening_camera=compare_photos(a, b)))
        if include_delivery_timing:
            games[-1]["delivery_timing"] = delivery_timing(a, b)
        if align_active:
            games[-1]["active_input_alignment"] = active_input_alignment(a, b)
    return dict(**{k: left[k] for k in fields}, first_platform=left["platform"], second_platform=right["platform"],
                first_report=left_audit["report_sha256"], second_report=right_audit["report_sha256"],
                games=games)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("first", "second", "output"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--delivery-timing", action="store_true",
                     help="Compare the received and effective frames of acknowledged input programs")
    cli.add_argument("--align-active", action="store_true",
                     help="Compare ordered non-skip programs on exact and adjacent applied grids")
    args = cli.parse_args()
    save(args.output, compare(args.first, args.second, include_delivery_timing=args.delivery_timing,
                              align_active=args.align_active))
