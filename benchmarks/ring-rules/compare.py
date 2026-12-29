"""Reconstruct the original organizer requests and score delivered moves from JPEGs."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


DRIVER = run_path(str(Path(__file__).with_name("play.py")))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(folder, name, case, notebook, referee, turns, score):
    from gga.protocol import validate

    game, official = referee["clock"](folder, case, notebook)
    steps = game["steps"]
    previous = None
    requests = sha256()
    jpeg_bytes = skips = 0
    longest = 0
    ticks = range(4, case["seconds"] * 20, 4)
    for tick, (row, context, packet, _, _) in zip(ticks, turns(folder, steps), strict=True):
        info = packet["info"]
        require([info["width"], info["height"]] == case["viewport"]
                and info["fps"] == 20 and info["grid_frames"] == 4
                and not {"title", "genre", "game_id"}.intersection(info)
                and all(info[key] == case[key] for key in ("description", "controls")),
                f"Changed practice rules at frame {tick}")
        require(packet["frame"] == tick and packet["elapsed_s"] == tick / 20
                and packet["image"] == packet["frames"][-1][1]
                and len(packet["image"]) == row["image_bytes"] and 0 <= row["relay_ms"] < 200,
                f"Missing or late observation at frame {tick}")
        require(row["previous"] == packet["last_action"], f"Receipt differs at frame {tick}")
        referee["receipt"](packet, previous)
        if previous and previous["tool"] == "click":
            params = previous["params"]
            require(packet["held"]["pointer"] == [params["x"], params["y"]], "Wrong click location")
        require(validate(row["tool"], row["params"], *case["viewport"]) == row["params"],
                f"Invalid reply at frame {tick}")
        requests.update(bytes.fromhex(context["wire_sha256"]))
        jpeg_bytes += row["image_bytes"]
        skips += row["tool"] == "skip"
        longest = max(longest, row["relay_ms"])
        previous = row
    require(skips == official["cadence_stats"]["skipped"] and not any(game["missed_reply_clocks"].values())
            and game["frame_hashes"] == dict(frames=steps, jpeg_bytes=jpeg_bytes), "Wrong reply totals")

    settings = case["seconds"], case["count"], case["day"], case["salt"]
    card = score(folder, name, notebook, settings)
    require(card["complete_schedule"] and card["sdk_clean"] and card["input_timeouts"] == 0
            and card["decisions"] == steps and card["receipts"] == steps - 1,
            f"Incomplete schedule for {folder.name}")
    card.update(agent=game["source_sha256"], browser=official["render_stats"]["browser"],
                longest_ms=longest, request_digest=requests.hexdigest(),
                evidence={file: referee["digest"](folder / file) for file in referee["FILES"]})
    return card


def compare(lab, benchmarks, kit):
    require(__debug__, "Enable assertions for the public ring referee")
    frozen = DRIVER["plan"](lab, benchmarks)
    require(DRIVER["read"](lab / "browser.json") == frozen, "Browser registration changed")
    DRIVER["check_sdk"](benchmarks, kit)
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client

    referee = run_path(str(benchmarks / DRIVER["CLOCK"]))
    camera = run_path(str(benchmarks / DRIVER["CAMERA"]))["camera_turns"]
    turns = partial(camera, serialize=partial(Client.serialize_request, None))
    score = run_path(str(benchmarks / DRIVER["SCORE"]))["score"]
    games = {}
    for name, case in frozen["cases"].items():
        pair = {}
        for role, notebook in frozen["notebooks"].items():
            folder = lab / "pairs" / f"{name}-{role}"
            pair[role] = verify(folder, name, case, notebook, referee, turns, score)
        require(all(pair["parent"][k] == pair["trial"][k] for k in
                    ("first_photo", "seed", "browser", "decisions")), f"Different starts for {name}")
        games[name] = pair
        print(name, pair["parent"]["game_drops"], pair["trial"]["game_drops"], "drops", flush=True)
    for role in frozen["notebooks"]:
        require(len({pair[role]["agent"] for pair in games.values()}) == 1, "Agent changed between games")
    passed = all(games[name]["trial"]["minimum_met"] and games[name]["trial"]["game_drops"] == drops
                 for name, drops in (("default", 7), ("five", 31)))
    return dict(registration=frozen["registration"], browser_sha256=DRIVER["digest"](lab / "browser.json"),
                games=games, passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    report = compare(args.lab, args.benchmarks, args.kit)
    DRIVER["save"](args.output, report)
    sys.exit(0 if report["passed"] else 1)
