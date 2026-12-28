"""Verify the two 30-second public practice recordings from the receipt repair."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from runpy import run_path

import numpy as np
from PIL import Image
import polars as pl


READERS = {
    "submission-output/compact-policy-sources/notebook_imports.py":
        "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
    "ring-stacking/verify.py": "589adb99680e09cdcaa1beb4be60de7658df5250c4da072e2468602f9f18fa44",
    "odd-color-tiles/square_evidence.py": "5f7156cf8d7b82551ed53d1689ed6fd6464876cffab02ca44d9cbb8c57a4b2af",
}
# The first briefing and tool catalog are from the original wide recordings.
FIXTURES = {
    "ring": ("2032-12-29", "ring-wide-v1", 2317973340,
             "4f7077432ae81bc6b32a656ed79ff1ccf7bc856d0c9290185f43f3e3b03898d1",
             "650b8d65e02ce98f2b4369cae217c9df1bfb65bce395381d0d86758a9a78d681"),
    "shade": ("2033-06-03", "shade-wide-v1", 1788971861,
              "dba4f0f4dee97a7e3d04fde3f1f6f210eb220a6aa89dde3b84dcdb6afbf9b012",
              "5f477af31e13f09d5cacf6c61e96319de38e80a371eacfc679701b9f32b8bfe0"),
}
FILES = ("practice.json", "gga_run_details.json", "submission.parquet", "turns.jsonl",
         "pictures.json", "camera-requests.jsonl", "notebook/listening.json")


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def digest(data):
    return sha256(data).hexdigest()


def manifest(record):
    return digest(json.dumps(record, sort_keys=True).encode())


def reader(benchmarks, name):
    source = benchmarks / name
    require(digest(source.read_bytes()) == READERS[name], "Changed reader " + name)
    return run_path(str(source))


def clock(game, practice, official):
    day, salt, seed, _, _ = FIXTURES[game]
    require(practice["game"] == official["game_id"] == "board" and official["status"] == "ok"
            and practice["practice_date"] == day and practice["practice_seed_salt"] == salt
            and practice["seed"] == official["seed"] == seed, "Incorrect wide fixture or gateway status")
    render = official["render_stats"]
    cadence = official["cadence_stats"]
    grid = practice["decision_grid"]
    require(practice["minutes"] == .5 and practice["game_s"] == official["elapsed_s"] == render["game_s"] == 30
            and practice["wall_capped_s"] is render["wall_capped_s"] is None and render["headless"]
            and official["picture_stats"]["drawn"] == 600 and practice["last_observation_s"] == 29.8
            and practice["steps"] == official["steps"] == cadence["replies"] == grid["observed_points"] == 149
            and (grid["first_frame"], grid["last_frame"], grid["grid_frames"]) == (4, 596, 4)
            and grid["gaps"] == grid["unobserved_points"] == 0, "Incomplete 30-second practice")
    for record, keys in (
        (practice, ("refused", "dropped", "agent_errors")),
        (official, ("action_errors", "dropped")),
        (official["picture_stats"], ("late",)),
        (render, ("input_timeouts", "hangs")),
        (cadence, ("refused", "dropped", "replaced", "behind", "reloads", "relaunches")),
    ):
        for key in keys:
            require(record[key] == 0, "Gateway reported " + key)
    require(not render["reader_lost"] and not render["observer_failures"], "Incomplete observation")


def check_reply(game, turn, info):
    params = turn["params"]
    if turn["tool"] == "skip":
        return turn["key"] is None and params == {}
    if game == "ring":
        return (turn["tool"] == "press_key" and turn["key"] in ("ArrowLeft", "ArrowRight", "Space")
                and params == {"key": turn["key"]})
    return (turn["tool"] == "click" and turn["key"] is None and set(params) == {"x", "y"}
            and type(params["x"]) is type(params["y"]) is int
            and 0 <= params["x"] < info["width"] and 0 <= params["y"] < info["height"])


def check_feedback(previous, fields, frame):
    ack = fields["last_action"]
    ran, received = ack["run_frame"], ack["received_frame"]
    require(ack["tool"] == previous["tool"] and ack["frame"] == frame and ack["ok"] is True
            and type(ran) is type(received) is int and previous["frame"] < ran <= received < frame
            and ack["error"] is None
            and not any(ack.get(k) for k in ("notice", "refused", "dropped", "replaced", "late")),
            f"Missing, late or rejected receipt at frame {frame}")
    if previous["tool"] != "skip":
        params = previous["params"]
        keys = [params["key"]] if "key" in params else []
        expected = dict(keys=keys, buttons=[] if keys else ["left"], x=params.get("x"), y=params.get("y"),
                        start_frame=frame, end_frame=frame + 2)
        require(fields["program"][0] == expected, f"Different delivered command at frame {frame}")


def camera(game, folder, files, turns):
    packets = json.loads(files["pictures.json"])
    requests = list(map(json.loads, files["camera-requests.jsonl"].splitlines()))
    require(len(turns) == len(packets) == len(requests) == 149, "Missing decision, picture or request")
    first = packets[0]["info"]
    briefing, catalog = FIXTURES[game][-2:]
    require(manifest(first) == briefing and manifest(requests[0]["tools"]) == catalog,
            "Different briefing, viewport or controls")
    require(turns[0]["previous"] == {}, "Unexpected initial feedback")
    sizes = {}
    for index, (turn, packet, request) in enumerate(zip(turns, packets, requests, strict=True)):
        frame = (index + 1) * 4
        fields = request["fields"]
        require(turn["frame"] == packet["frame"] == request["frame"] == frame
                and turn["seconds"] == packet["seconds"] == frame / 20
                and turn["fps"] == 20 and turn["grid_frames"] == 4 and not turn.get("agent_error")
                and turn["image_sha256"] == packet["image"] == packet["recent"][-1][1]
                and fields["last_action"] == turn["previous"]
                and fields["info"] == dict(first, remaining_s=round(30 - frame / 20, 1))
                and packet["info"] in (None, fields["info"])
                and ("tools" not in request or manifest(request["tools"]) == catalog),
                f"Inconsistent camera request at frame {frame}")
        require(check_reply(game, turn, first), f"Invalid command at frame {frame}")
        if index:
            check_feedback(turns[index - 1], fields, frame)
        require(len(packet["recent"]) == 4, f"Incomplete camera history at frame {frame}")
        for tick, (seconds, key) in zip(range(frame - 3, frame + 1), packet["recent"], strict=True):
            require(seconds == tick / 20 and re.fullmatch("[0-9a-f]{64}", key), f"Bad sample at {tick}")
            if key not in sizes:
                raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
                require(digest(raw) == key, f"Changed JPEG at {tick}")
                with Image.open(BytesIO(raw)) as photo:
                    require(photo.format == "JPEG" and photo.size == (first["width"], first["height"]),
                            f"Unexpected photograph at {tick}")
                    photo.load()
                sizes[key] = len(raw)
        require(turn["image_bytes"] == sizes[packet["image"]], f"Wrong JPEG size at frame {frame}")
    require(turns[-1]["tool"] == "skip", "Final command lacks a subsequent receipt")
    return len(sizes)


def ring_result(benchmarks, folder, notebook):
    inspect = reader(benchmarks, "ring-stacking/verify.py")["inspect_game"]
    card, _ = inspect(folder, "wide", notebook, delivery_clock="frame")
    require(card["complete_schedule"] and card["delivered_controls_allowed"], "Unverified ring controls")
    card["legal_transfers"] = sum(item["legal_and_delivered"] for item in card["transfers"])
    card["passed"] = card["completed"] and card["legal_transfers"] == 7 and bool(card["final_photo"])
    return card


def hud(folder, key):
    # On the 840 x 680 wide board the digits follow “Round” and three green dots show lives.
    with Image.open(folder / "pictures" / (key + ".jpg")) as photo:
        rgb = np.asarray(photo.convert("RGB"))
    digits = rgb[46:61, 184:202].min(axis=2) > 150
    dots = rgb[53, [668, 681, 694]]
    lives = int(np.count_nonzero((dots[:, 1] > 160) & (dots[:, 0] < 130)))
    return digits, lives


def shade_result(benchmarks, folder, turns):
    squares = reader(benchmarks, "odd-color-tiles/square_evidence.py")
    checks = squares["verify"](folder)["checks"]
    require(len(checks) == sum(t["tool"] == "click" for t in turns), "Unaccounted click")
    for i, check in enumerate(checks):
        frame = check["frame"]
        check["delivered"] = turns[frame // 4]["previous"]["frame"]
        after = checks[i + 1]["frame"] if i + 1 < len(checks) else turns[-1]["frame"]
        post = turns[after // 4 - 1]["image_sha256"]
        if i == 0 and check["outcome"] == "outside verified grid":
            # The original wide opening has one bright Play button at this location.
            x, y = check["click"]["x"], check["click"]["y"]
            with Image.open(folder / "pictures" / (check["pre_image"] + ".jpg")) as photo:
                button = np.asarray(photo.convert("L"))[355:396, 232:608]
            with Image.open(folder / "pictures" / (post + ".jpg")) as photo:
                grid = squares["square_grid"](photo.convert("RGB"))
            if (232 <= x < 608 and 355 <= y < 396 and np.mean(button > 160) > .85
                    and grid is not None and check["pre_image"] == turns[0]["image_sha256"]):
                check.update(outcome="opened pictured game", post_frame=after, post_image=post)
        elif "target_box" in check:
            before_digits, lives = hud(folder, check["pre_image"])
            after_digits, remaining = hud(folder, post)
            changed = int(np.count_nonzero(before_digits != after_digits))
            check.update(lives_before=lives, lives_after=remaining, changed_round_pixels=changed)
            if remaining < lives:
                check["outcome"] = "lost a life"
            elif (check["outcome"] == "target contact, progression unresolved"
                  and lives == remaining == 3 and changed >= 6):
                # The clock can expire during the transition before a new grid settles.
                check.update(outcome="confirmed round change", post_frame=after, post_image=post)
        if "post_frame" in check:
            require(check["delivered"] <= check["post_frame"] <= after, "Out-of-order click evidence")
    outcomes = Counter(check["outcome"] for check in checks)
    correct = outcomes["confirmed new board"] + outcomes["confirmed round change"]
    wrong = outcomes["incorrect contact"] + outcomes["lost a life"]
    opened = outcomes["opened pictured game"]
    unresolved = len(checks) - opened - correct - wrong
    return dict(clicks=len(checks), opened=bool(opened), correct=correct, wrong=wrong, unresolved=unresolved,
                outcomes=dict(outcomes), checks=checks, final_photo=turns[-1]["image_sha256"],
                passed=opened == 1 and correct >= 20 and wrong == unresolved == 0)


def measure(benchmarks, book, folder, game):
    files = {name: (folder / name).read_bytes() for name in FILES}
    practice = json.loads(files["practice.json"])
    official, = json.loads(files["gga_run_details.json"])["per_game_results"]
    clock(game, practice, official)
    gateway = pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts()
    require(gateway == [practice["gateway_row"]] == [dict(game_id="board", score=official["normalized_score"])],
            "Gateway result disagrees with practice")
    notebook = digest(book)
    cells = reader(benchmarks, "submission-output/compact-policy-sources/notebook_imports.py")["python_cells"]
    emitted = list(cells(json.loads(book)))
    installed = {p.name: digest(p.read_bytes()) for p in (folder / "notebook").glob("*.py")}
    require(practice["notebook_sha256"] == json.loads(files["notebook/listening.json"])["notebook_sha256"] == notebook
            and len(emitted) == len(installed) and installed == {name: digest(raw) for name, raw in emitted}
            and installed["agent.py"] == practice["source_sha256"], "Different notebook or installed modules")
    turns = list(map(json.loads, files["turns.jsonl"].splitlines()))
    unique = camera(game, folder, files, turns)
    actions = Counter(t["tool"] for t in turns)
    require(official["cadence_stats"]["skipped"] == actions["skip"]
            and practice["frame_hashes"] == dict(frames=len(turns), jpeg_bytes=sum(t["image_bytes"] for t in turns)),
            "Incorrect action or picture totals")
    result = ring_result(benchmarks, folder, notebook) if game == "ring" else shade_result(benchmarks, folder, turns)
    result.update(notebook=notebook, modules_sha256=manifest(installed), seed=practice["seed"],
                  seconds=practice["game_s"], rendered=official["picture_stats"]["drawn"], decisions=len(turns),
                  receipts=len(turns) - 1, camera_frames=len(turns) * 4, unique_images=unique,
                  controls=dict(actions), cadence=official["cadence_stats"],
                  evidence={name: digest(raw) for name, raw in files.items()})
    return result


def score(benchmarks, book, ring_run, shade_run):
    report = dict(notebook=digest(book), readers=READERS, scorer=digest(Path(__file__).read_bytes()),
                  eligible=True, reasons=[])
    for game, folder in (("ring", ring_run), ("shade", shade_run)):
        try:
            result = measure(benchmarks, book, folder, game)
        except Exception as exc:
            # Reader errors can contain machine-specific paths. Keep the failure and its category.
            reason = str(exc) if isinstance(exc, Invalid) else type(exc).__name__
            report["reasons"].append(f"{game}: {reason}")
            report["eligible"] = False
            result = dict(passed=False, error=reason)
        else:
            if not result["passed"]:
                report["reasons"].append(f"{game}: measured outcome below requirement")
        report[game] = result
    report["passed"] = not report["reasons"]
    report["outcome"] = "qualified" if report["passed"] else "measured_miss" if report["eligible"] else "invalid"
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "notebook", "ring_run", "shade_run", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a fresh output file")
    result = score(args.benchmarks, args.notebook.read_bytes(), args.ring_run, args.shade_run)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["outcome"], *result["reasons"])
    raise SystemExit(0 if result["passed"] else 1 if result["eligible"] else 2)
