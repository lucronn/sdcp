"""Replay the rejected notebook on two saved 20 Hz practice cameras.

Run with the practice Python environment and the original native installation.
Pass the incumbent notebook, the settled-slides run directory and a fresh JSON path.
Offsets are frames since the key request. Each opportunity is evaluated in isolation.
"""
from argparse import ArgumentParser
from collections import Counter
from copy import copy
from hashlib import sha256
import json
from pathlib import Path
import sys


INCUMBENT = "dc80406f5258e4459cfd81596d437bf0e9db724d894124864bf05bc228174742"
TRIAL = "da07c86f705c7b77a9cae022a5469fbf9027d23531aa55c11bf3d4da513c7c66"
RUNS = {"attempt-1": 1099293764, "fresh-2/trial": 2955989129}


def verified(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {path.name}")
    return raw


def camera(game, agent):
    from gga.protocol import Observation

    pictures = json.loads((game / "pictures.json").read_bytes())
    rows = list(map(json.loads, (game / "turns.jsonl").read_bytes().splitlines()))
    requests = map(json.loads, (game / "camera-requests.jsonl").read_bytes().splitlines())
    observations = []
    for i, (picture, row, request) in enumerate(zip(pictures, rows, requests, strict=True)):
        frame = (i + 1) * 4
        fields = request["fields"]
        info = fields["info"]
        if not (picture["frame"] == row["frame"] == request["frame"] == frame
                and picture["seconds"] == row["seconds"] == frame / 20
                and info["fps"] == 20 and info["grid_frames"] == 4
                and info["controls"] == pictures[0]["info"]["controls"]
                and fields["last_action"] == row["previous"]
                and len(picture["recent"]) == 4
                and picture["recent"][-1][1] == picture["image"] == row["image_sha256"]):
            raise ValueError(f"Inconsistent recording at frame {frame}")
        recent = []
        for number, (time, pin) in enumerate(picture["recent"], frame - 3):
            if time != number / 20 or len(pin) != 64 or not pin.isalnum():
                raise ValueError(f"Invalid camera sample at frame {number}")
            recent.append((time, verified(game / "pictures" / f"{pin}.jpg", pin)))
        obs = Observation(image=recent[-1][1], frames=recent, frame=frame, elapsed_s=frame / 20,
                          held=picture["held"], **fields)
        if i and not agent.merge_receipt(obs, rows[i - 1]["tool"]):
            raise ValueError(f"Missing or failed receipt at frame {frame}")
        observations.append(obs)
    if len(observations) != 149:
        raise ValueError("Expected a complete 30-second camera")
    return observations, rows


def merge_gutters(agent, image, geometry, board, direction):
    """Probe the separator of the first equal pair in each packed leading run."""
    x, y, dx, dy, size = geometry
    ux, uy = ((1, 0), (0, 1), (-1, 0), (0, -1))[direction]
    pitch = dx if ux else dy
    for line in agent.SLIDE_LINES[direction]:
        for dest, source in zip(line, line[1:]):
            if not board[dest] or not board[source]:
                break
            if board[dest] != board[source]:
                continue
            samples = []
            for side in (-.24 * size, .24 * size):
                a = x + (source % 4) * dx - uy * side
                b = y + (source // 4) * dy + ux * side
                face = image.getpixel((round(a + ux * .24 * size), round(b + uy * .24 * size)))
                for offset in (.48 * pitch, .52 * pitch):
                    point = round(a + ux * offset), round(b + uy * offset)
                    if agent.tile_color_distance(image.getpixel(point), face) >= 16:
                        samples.append((point, face))
            if len(samples) == 4:
                yield tuple(samples)
            break


def measure(agent, puzzle, window, key, stats, opportunities):
    start, applied, decision, settled = window
    board = puzzle.last_board
    direction = puzzle.keys.index(key)
    before = agent.game_thumbnail(start.image, 512)
    images = [agent.game_thumbnail(jpeg, 512) for _, jpeg in decision.frames]
    x, y, dx, dy, _ = puzzle.geometry
    corners = [(round(x + i * dx), round(y + j * dy)) for i in (-.5, 3.5) for j in (-.5, 3.5)]
    anchors = tuple((point, before.getpixel(point)) for point in corners)
    gutters = tuple(merge_gutters(agent, before, puzzle.geometry, board, direction))
    merge = agent.SlideInMotion(board, direction, start.frame, 4, before.size, anchors, gutters)
    stats["ordinary_windows"] += 1
    visible = {}
    for name, watch in (("empty", puzzle.motion), ("merge", merge)):
        offsets = [n for n, image in enumerate(images, 5) if watch and watch.crossed(image)]
        visible[name] = offsets
        stats[f"{name}_direct"] += 8 in offsets
        stats[f"{name}_intermediate"] += bool(offsets[:-1] if 8 in offsets else offsets)
        stats[f"{name}_extra_at_6"] += 6 in offsets and 8 not in offsets
        stats[f"{name}_at_5_or_7"] += 5 in offsets or 7 in offsets

    # Read the two following decisions without mutating the replayed planner.
    probe = copy(puzzle)
    acknowledged = probe.observed_board(agent.game_thumbnail(applied.image, 512), applied.elapsed_s)
    latest = probe.observed_board(images[-1], decision.elapsed_s)
    moved, _ = agent.slide_move(board, direction)
    if not (acknowledged == board and agent.merge_receipt(applied, "press_key")
            and agent.merge_receipt(decision, "skip") and moved != board):
        raise ValueError(f"Unconfirmed move at frame {start.frame}")
    if latest is not None or probe.pending_recovery is not None:
        return
    turn = agent.unanimous_merge_turn(board, direction) or agent.majority_merge_turn(board, direction)
    if turn is None:
        return
    choice, successors = turn
    direct = 8 in visible["empty"]
    extra = 6 in visible["empty"] and not direct
    gutter = 8 in visible["merge"] and not direct
    stats["guarded_direct"] += direct
    stats["guarded_extra_at_6"] += extra
    stats["guarded_extra_merge_at_8"] += gutter
    if not (extra or gutter):
        return
    # Only the retrospective comparison uses the later settled board.
    after = probe.observed_board(agent.game_thumbnail(settled.image, 512), settled.elapsed_s)
    if after not in successors:
        raise ValueError(f"Missing settled successor of frame {start.frame}")
    opportunities.append({"request": start.frame, "decision": decision.frame, "key": puzzle.keys[choice],
                          "empty_at_6": extra, "merge_at_8": gutter,
                          "same_as_settled_choice": choice == agent.slide_direction(after)})


def replay(agent, game, seed, build):
    from gga.protocol import tools, validate

    practice = json.loads((game / "practice.json").read_bytes())
    if (practice["notebook_sha256"], practice["source_sha256"], practice["seed"]) != (
            TRIAL, build["files"]["agent.py"], seed):
        raise ValueError("Wrong practice build or seed")
    for filename, pin in build["files"].items():
        verified(game / "notebook" / filename, pin)
    observations, rows = camera(game, agent)
    player = agent.Agent()
    stats = Counter()
    opportunities = []
    for i, (obs, row) in enumerate(zip(observations, rows, strict=True)):
        size = obs.info["width"], obs.info["height"]
        result = player.step(obs, tools(*size))
        validate(result.tool, result.params, *size)
        if (result.tool, result.params) != (row["tool"], row["params"]):
            raise ValueError(f"Replay mismatch on seed {seed} at frame {obs.frame}")
        stats["matched_decisions"] += 1
        if result.tool == "press_key":
            puzzle = player.unfamiliar.sliding
            if puzzle.settling:
                stats["recorded_early"] += 1
            elif i + 3 < len(rows):
                measure(agent, puzzle, observations[i:i + 4], result.params["key"], stats, opportunities)
    if stats["guarded_direct"] != stats["recorded_early"]:
        raise ValueError("Direct motion count disagrees with replay")
    return {"seed": seed, **stats, "additional_opportunities": opportunities}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("incumbent", "recordings", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    trial = args.recordings / "trial"
    verified(args.incumbent, INCUMBENT)
    verified(trial / "sdcp-contest.ipynb", TRIAL)
    build = json.loads((trial / "build.json").read_bytes())
    if build["parent"] != INCUMBENT or build["notebook"] != TRIAL:
        raise ValueError("Wrong trial manifest")
    installed = args.recordings / "attempt-1/numbers"
    notebook = installed / "game/notebook"
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(notebook), str(installed / "kit")]
    import agent
    import merge_board

    if merge_board._engine() is None:
        raise RuntimeError("The retained native merge planner is required")
    report = {
        "incumbent_sha256": INCUMBENT, "trial_sha256": TRIAL,
        "native_sha256": sha256((notebook / "merge_board_v1.so").read_bytes()).hexdigest(),
        "scope": "Isolated opportunities on recorded trajectories. Witnesses can overlap.",
        "offsets": "Request at 0, application at 4, recent frames 5 through 8, next decision at 8.",
        "runs": [replay(agent, args.recordings / run / "numbers/game", seed, build)
                 for run, seed in RUNS.items()],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
