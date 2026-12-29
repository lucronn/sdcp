"""Exercise the opening on registered packets, with per-frame adverse controls."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from probe import ENTER, WAIT, opening, picture, take_step


def actions(packets, player=None):
    from agent import Agent

    if player is None:
        player = Agent()
    return [take_step(player, packet) for packet in packets]


def encode(image, quality=93):
    stream = BytesIO()
    image.save(stream, format="JPEG", quality=quality, subsampling=0)
    return stream.getvalue()


def still(obs, jpeg):
    obs.image = jpeg
    obs.frames = [(t, jpeg) for t, _ in obs.frames]


def column_checks(benchmarks):
    import agent
    from column_game import final_drop, match_schedule, won

    old = opening(benchmarks, "followup", "columns", override="trial")
    start = old[0][0]
    prefix = start.info["description"].rsplit(". ", 1)[0] + ". "
    rules = [
        ("After a draw, a fresh board opens.", ["draw"]),
        ("Another board opens after a win or draw until the 30 seconds run out.", ["win", "draw"]),
        ("The next game starts after a win until time runs out.", ["win"]),
        ("A new round automatically begins after a loss or a draw.", ["draw", "loss"]),
        ("A fresh board appears after a win or a loss until the timer expires.", ["loss", "win"]),
        ("A new match follows each result.", ["draw", "loss", "win"]),
    ]
    drops = []
    for line, outcomes in rules:
        packets = deepcopy(old[:3])
        for obs, _, _ in packets:
            obs.info["description"] = prefix + line
        player = agent.Agent()
        result = actions(packets, player)
        assert result[:2] == [ENTER, WAIT] and result[2][0] == "click", (line, result)
        assert player.unfamiliar.columns.repeat_after == frozenset(outcomes)
        point = result[2][1]
        assert abs(point["x"] - 320) < 12 and abs(point["y"] - 348) < 12
        drops.append(point)

    blocked = ["The game starts after the signal.", "Wait for the bell.", "The computer goes first.",
               "Only after you see blue, press Enter to start.", "Press Space to start.",
               "Do not press Enter.", "Starting is disabled."]
    for text in blocked:
        packet = deepcopy(old[0])
        packet[0].info["description"] += " " + text
        assert actions([packet]) == [WAIT], text

    manual = ["Another board opens after a win or draw if you click.",
              "Another board opens after a win or a signal.",
              "A new match starts after the timer expires.",
              "A fresh board opens after a draw until you press Space.",
              "The next board opens after a win. The players alternate.",
              "A fresh board appears after a win. Start the next board manually.",
              "Another board opens after a loss. The next board is disabled."]
    for text in manual:
        assert match_schedule(text, "") == (frozenset(), frozenset()), text

    faults = ["held", "missing", "still_title", "motion", "conflicting_key", "printed_key"]
    for fault in faults:
        test = deepcopy(old[:3])
        ready = test[2][0]
        if fault == "held":
            ready.held["keys"] = ["Enter"]
        elif fault == "missing":
            test[1][0].last_action = {}
        elif fault == "still_title":
            still(ready, start.image)
        elif fault == "motion":
            ready.frames[1] = (ready.frames[1][0], start.image)
        elif fault == "conflicting_key":
            for obs, _, _ in test:
                obs.info["controls"] = obs.info["controls"].replace("Enter", "Space")
        else:
            image = picture(ready.image)
            image.paste(picture(start.image).crop((166, 250, 474, 302)), (166, 2))
            still(ready, encode(image))
            assert agent.key_prompt(ready.image, "Enter")
        expected = [WAIT] * 3 if fault == "conflicting_key" else [ENTER, WAIT, WAIT]
        assert actions(test) == expected, fault

    # Use the earlier legal drop sequences for all three outcomes. Test each
    # permitted finish against every sequence and a wrong final request.
    position = run_path(str(benchmarks / "round-entry/rematches/test_rematches.py"), init_globals={"won": won})["position"]
    sequences = {"win": "3031313", "loss": "03031313", "draw": "565034000263052656562420434265231144313111"}
    matrix = {}
    for result, sequence in sequences.items():
        tail = 1 if len(sequence) % 2 else 2
        before, _ = position(sequence[:-tail])
        sides, moves = position(sequence)
        row = {}
        for permitted in sequences:
            only = frozenset([permitted])
            row[permitted] = final_drop(before, moves[-tail], *sides, only)
            assert row[permitted] == (result == permitted)
            assert not final_drop(before, moves[0], *sides, only)
        matrix[result] = row
    return dict(drops=drops, blocked=blocked, manual=manual, faults=faults, finishes=matrix)


def perturb(packets, index, fault):
    """Re-encode all eight frames so the edit and its control share a JPEG pass."""
    from PIL import ImageDraw

    moved = deepcopy(packets[:4])
    label = picture(moved[0][0].image)
    for turn in (2, 3):
        obs = moved[turn][0]
        frames = []
        for tick, (time, jpeg) in enumerate(obs.frames):
            image = picture(jpeg)
            if turn == index and tick == 1:
                if fault == "board":
                    ImageDraw.Draw(image).rectangle((217, 64, 229, 76), fill="red")
                elif fault == "prompt":
                    ImageDraw.Draw(image).rectangle((54, 337, 69, 348), fill="black")
                elif fault == "edge":
                    ImageDraw.Draw(image).rectangle((202, 89, 209, 100), fill="red")
                elif fault == "size":
                    image = image.crop((0, 0, 632, 400))
                elif fault == "wide":
                    ImageDraw.Draw(image).line((70, 13, 318, 13), fill="white", width=3)
            if fault == "old_label" and turn == index:
                image.paste(label.crop((20, 322, 192, 368)), (20, 322))
            if fault == "shifted" and turn == index:
                image.paste(label.crop((207, 49, 620, 383)), (193, 49))
            if fault == "unchanged_board":
                image.paste(label.crop((207, 49, 620, 383)), (207, 49))
            if fault == "unchanged_command":
                image.paste(label.crop((14, 318, 194, 375)), (14, 318))
            frames.append((time, encode(image)))
        obs.frames = frames
        obs.image = frames[-1][1]
    return moved


def field_checks(benchmarks):
    import agent

    packets = opening(benchmarks, "crossed", "field", take=6)
    opening_pair = packets[:4]
    start = [ENTER, WAIT, WAIT]
    expected = actions(opening_pair)
    assert expected[:3] == start and expected[3] == ["click", {"x": 234, "y": 76}]
    assert actions(perturb(opening_pair, -1, "")) == expected
    held_back = []
    for fault in ("missing", "refused", "dropped", "late", "replaced", "failed", "moving_title"):
        test = deepcopy(opening_pair)
        receipt = test[1][0].last_action
        if fault == "missing":
            test[1][0].last_action = {}
        elif fault == "late":
            receipt["run_frame"] = 9
        elif fault == "failed":
            receipt["ok"] = False
        elif fault == "moving_title":
            test[0][0].frames[1] = (test[0][0].frames[1][0], test[2][0].image)
        elif fault == "dropped":
            receipt["dropped"] = [{"code": "input_failed"}]
        else:
            receipt[fault] = True
        result = actions(test)
        assert result[0] == (WAIT if fault == "moving_title" else ENTER), fault
        assert all(r == WAIT for r in result[1:]), (fault, result)
        held_back.append(fault)
    for turn in (2, 3):
        for fault in ("board", "edge", "prompt", "wide", "size", "shifted", "old_label"):
            test = perturb(opening_pair, turn, fault)
            assert actions(test) == start + [WAIT], (fault, turn)
            held_back.append(f"{fault}-{turn}")
        for fault in ("receipt", "refused", "late", "held", "program", "missing_frame", "stale"):
            test = deepcopy(opening_pair)
            ready = test[turn][0]
            if fault == "held":
                ready.held["buttons"] = ["left"]
            elif fault == "program":
                ready.program_left_s = 0.1
            elif fault == "missing_frame":
                ready.frames.pop(1)
            elif fault == "stale":
                ready.frames[1] = ready.frames[0]
            elif fault == "receipt":
                ready.last_action = {}
            elif fault == "late":
                ready.last_action["received_frame"] = ready.frame + 1
            else:
                ready.last_action[fault] = True
            assert actions(test) == start + [WAIT], (fault, turn)
            held_back.append(f"{fault}-{turn}")
    for fault in ("unchanged_board", "unchanged_command"):
        assert actions(perturb(opening_pair, -1, fault)) == start + [WAIT]
        held_back.append(fault)
    for stationary in (2, 3):
        mixed = deepcopy(opening_pair)
        still(mixed[stationary][0], mixed[stationary][0].image)
        assert actions(mixed) == expected
        other = 5 - stationary
        changed = perturb(mixed, other, "board")
        assert actions(changed) == start + [WAIT]
        held_back.append(f"first_motion-{other}")
    gap = [packets[i] for i in (0, 1, 2, 4, 5)]
    assert actions(gap) == start + [WAIT, expected[-1]]
    player = agent.Agent()
    assert actions(opening_pair[:3], player) == start
    assert actions(opening_pair, player) == expected
    # The earlier player continued to skip. Its next receipt cannot confirm our click.
    assert actions(packets[4:], player) == [WAIT, WAIT]
    return dict(actions=expected, held_back=held_back, reset=True, gap=True, pending=True)


def main():
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "benchmarks"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/tour")]
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "minefield.py")}
    print(json.dumps(dict(modules=pins, columns=column_checks(args.benchmarks),
                          field=field_checks(args.benchmarks)), indent=2))


if __name__ == "__main__":
    main()
