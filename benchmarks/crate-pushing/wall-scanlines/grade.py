"""Check original game pictures, accepted push geometry, native clocks and both board readers."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import subprocess
import sys

from games import CASES, CRATES, HERE, read
from replay import load_player, serialize

EXPECTED_MODEL = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def board_readings(source, kit, role, camera):
    load_player(source, kit, role)
    import crate_puzzle as crate

    if role == "trial":
        import change_scan

        assert change_scan.neutral_line_reader()
        registration = crate.WallRegistration()
    else:
        registration = None
    packets = read(camera / "pictures.json")
    pictures = {}
    stream = []
    last = None
    for p in packets:
        for _, key in p["recent"]:
            if key != last:
                jpeg = (camera / "pictures" / (key + ".jpg")).read_bytes()
                assert sha256(jpeg).hexdigest() == key
                value = (
                    serialize(*crate.read_board(jpeg, registration=registration))
                    if registration
                    else serialize(*crate.read_board(jpeg))
                )
                if key in pictures:
                    assert pictures[key] == value
                pictures[key] = value
                last = key
            stream.append(key)
    content = json.dumps([pictures[k] for k in stream], separators=(",", ":")).encode()
    return dict(
        frames=len(stream),
        pictures=len(pictures),
        board_stream_sha256=sha256(content).hexdigest(),
    )


def grade_one(folder, role, model):
    checker = run_path(str(CRATES / "score.py"))["audit"]
    photo_transcripts = {}

    def confirm(key):
        from PIL import Image
        from tesserocr import PSM, PyTessBaseAPI

        assert (
            sha256((model / "eng.traineddata").read_bytes()).hexdigest()
            == EXPECTED_MODEL
        )
        with (
            Image.open(folder / "pictures" / (key + ".jpg")) as im,
            PyTessBaseAPI(path=str(model), lang="eng", psm=PSM.SPARSE_TEXT) as api,
        ):
            api.SetImage(im)
            text = api.GetUTF8Text()
        photo_transcripts[key] = text
        return "A Winner is You!" in text.splitlines()

    turns = [json.loads(v) for v in (folder / "turns.jsonl").read_bytes().splitlines()]
    camera = read(folder / "pictures.json")
    (game,) = read(folder / "gga_run_details.json")["per_game_results"]
    import pyarrow.parquet as pq

    practice = read(folder / "practice.json")
    (saved,) = pq.read_table(folder / "submission.parquet").to_pylist()
    assert (
        saved == practice["gateway_row"]
        and saved["game_id"] == game["game_id"] == "warehouse"
    )
    assert (
        practice["notebook_sha256"]
        == read(HERE / "builds.json")[role]["notebook"]
        == read(folder / "notebook/listening.json")["notebook_sha256"]
    )
    ticks = [p["frame"] for p in camera]
    times = [round(t * 20) for p in camera for t, _ in p["recent"]]
    assert (
        ticks == [t["frame"] for t in turns]
        and len(turns) == game["steps"] == practice["steps"]
    )
    assert not {"game_id", "title", "genre"} & camera[0]["info"].keys()
    clean = (
        ticks == list(range(4, 600, 4))
        and times == list(range(1, 597))
        and game["status"] == "ok"
        and game["picture_stats"]["drawn"] == 600
        and not game["action_errors"]
        and not any(
            game["cadence_stats"][k]
            for k in ("dropped", "refused", "replaced", "relaunches", "reloads")
        )
        and not any(
            game["render_stats"][k]
            for k in (
                "input_timeouts",
                "hangs",
                "relaunch_reasons",
                "reader_lost",
                "observer_failures",
                "wall_capped_s",
            )
        )
        and not any(
            practice[k] for k in ("agent_errors", "refused", "dropped", "wall_capped_s")
        )
    )
    row = dict(
        clean=clean,
        seed=game["seed"],
        decisions=len(turns),
        frames=len(times),
        missing_turns=sorted(set(range(4, 600, 4)) - set(ticks)),
        missing_frames=sorted(set(range(1, 597)) - set(times)),
        notebook=practice["notebook_sha256"],
        seconds=game["elapsed_s"],
    )
    clocks = [
        json.loads(v)
        for v in (folder / practice["decision_timing"]["file"])
        .read_bytes()
        .splitlines()
    ]
    assert all(
        c["ok"]
        and c["frame"] == t["frame"]
        and c["agent_clock"]["session"] == t["gateway_clock"]["session"]
        for c, t in zip(clocks, turns, strict=True)
    )
    assert practice["decision_timing"]["paired_calls"] == len(ticks)
    row.update(
        first_ms=clocks[0]["relay_ms"],
        whole_cpu_ms=sum(c["agent_thread_cpu_ns"] for c in clocks) / 1e6,
    )
    if not clean:
        row["gap_receipts"] = practice["decision_grid"]["gap_receipts"]
    if clean:
        data = checker(folder, seconds=30, confirm_win_text=confirm)
        active = [
            c
            for c in clocks
            if c["frame"] <= (data["win"]["frame"] if data["win"] else 596)
        ]
        changed = [
            c
            for i, c in enumerate(active)
            if i and camera[i]["image"] != camera[i - 1]["image"]
        ]
        row.update(
            win=data["win"],
            levels=data["levels"],
            steps=data["controls_with_following_picture"],
            terminal_text=photo_transcripts,
            active_cpu_ms=sum(c["agent_thread_cpu_ns"] for c in active) / 1e6,
            active_changed_turns=len(changed),
            changed_reply_ms=median(c["relay_ms"] for c in changed)
            if changed
            else None,
        )
    return (
        row,
        {t["frame"]: (t["tool"], t["params"]) for t in turns},
        {round(t * 20): k for p in camera for t, k in p["recent"]},
    )


def observed_finish(folder, camera, actions, reference):
    """Check the final move against an independently scored, byte-matched pair of pictures."""
    tick = next(
        (t for t, key in sorted(camera.items()) if key == reference["after"]), None
    )
    if tick is None or camera.get(tick + 1) != reference["confirmed"]:
        return None
    request = max(
        (t for t, (tool, _) in actions.items() if t < tick and tool == "press_key"),
        default=None,
    )
    if (
        request is None
        or camera.get(request) != reference["before"]
        or actions[request][1].get("key") != reference["key"]
    ):
        return None
    turns = [
        json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()
    ]
    following = next(t for t in turns if t["frame"] > request)
    reply = following["previous"]
    if not (
        following["frame"] == tick
        and reply["ok"]
        and reply["tool"] == "press_key"
        and request < reply["run_frame"] <= tick
    ):
        return None
    return dict(
        frame=tick,
        seconds=tick / 20,
        request=request,
        applied=reply["run_frame"],
        key=reference["key"],
        before=camera[request],
        after=camera[tick],
        confirmed=camera[tick + 1],
    )


def grade(root, model, sources, kit):
    results = {}
    for index, (size, _) in CASES.items():
        fixture = read(root / f"fixture-{index}.json")
        assert fixture["viewport"] == size
        pair = {}
        actions = []
        cameras = []
        for role in ("previous", "trial"):
            folder = root / f"board-{index}-{role}"
            pair[role], a, c = grade_one(folder, role, model)
            actions.append(a)
            cameras.append(c)
            outputs = []
            for reader in ("previous", "trial"):
                cmd = [
                    sys.executable,
                    __file__,
                    "board",
                    sources[reader],
                    kit,
                    reader,
                    folder,
                ]
                outputs.append(json.loads(subprocess.check_output(cmd)))
            assert outputs[0] == outputs[1]
            pair[role]["board_readings"] = outputs[0]
        assert pair["previous"]["seed"] == pair["trial"]["seed"]

        def compare(x, y):
            shared = x.keys() & y.keys()
            return dict(shared=len(shared), matching=sum(x[t] == y[t] for t in shared))

        pair["pictures"] = compare(*cameras)
        pair["actions"] = compare(*actions)
        for ix, (role, other) in enumerate(
            (("previous", "trial"), ("trial", "previous"))
        ):
            if not pair[role]["clean"] and pair[other].get("win"):
                pair[role]["observed_finish_after_gap"] = observed_finish(
                    root / f"board-{index}-{role}",
                    cameras[ix],
                    actions[ix],
                    pair[other]["win"],
                )
        results[str(index)] = pair
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    b = subs.add_parser("board")
    b.add_argument("source", type=Path)
    b.add_argument("kit", type=Path)
    b.add_argument("role")
    b.add_argument("camera", type=Path)
    g = subs.add_parser("games")
    for name in ("records", "model", "previous", "trial", "kit", "output"):
        g.add_argument(name, type=Path)
    args = cli.parse_args()
    if args.command == "board":
        print(json.dumps(board_readings(args.source, args.kit, args.role, args.camera)))
    else:
        results = grade(
            args.records,
            args.model,
            dict(previous=args.previous, trial=args.trial),
            args.kit,
        )
        args.output.write_text(json.dumps(results, indent=2) + "\n")
        for name, pair in results.items():
            print(
                name,
                pair["actions"],
                pair["pictures"],
                [
                    pair[r].get("win", {}).get("seconds")
                    if pair[r].get("win")
                    else None
                    for r in ("previous", "trial")
                ],
            )
