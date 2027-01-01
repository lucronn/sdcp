"""Swap the retained decision pictures at the first divergent move of two practice hosts."""

import argparse
from itertools import product
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

from PIL import Image

from compare_pack_transfer import verified_panel
from judge_schedule import copy_sdk, digest, read, verify_kit
from local_judge import participant
from prepare_pack_transfer import CASE, KIT, PACK, REGISTRATION, seal
from practice_pack_transfer import require


def run(title, local, case, output):
    plan = read(REGISTRATION)
    verify_kit(KIT, plan)
    source = CASE / "linux-source"
    runner = source / "runner/practice_notebook.py"
    book = source / "participant.ipynb"
    require(book, plan["notebook_sha256"])
    for name, sha in plan["runner_files"].items():
        require(runner.parent / name, sha)
    registry = PACK / "games.json"
    require(registry, plan["pack_files"]["games.json"])
    fixture = read(registry)["games"][title]
    hosted = case / "download/panel"
    collection = read(case / "download/collection.json")
    build = read(case / "build.json")
    request = read(case / "private-request.json")
    if (collection["numbered"] != f"{request['kernel']}/{request['version']}"
            or collection["build"] != digest(case / "build.json")
            or build["registration"] != digest(REGISTRATION)
            or build["notebook_sha256"] != request["notebook_sha256"]):
        raise ValueError("The numbered rehearsal differs from the registered sources")
    require(case / "download/pack-evidence.tar.gz", collection["archive"])
    require(hosted / "scores.json", collection["scores"])
    hosts = {"local": local, "kaggle": hosted}
    reports, prefixes, files = {}, {}, {}
    for host, folder in hosts.items():
        report, table = verified_panel(folder, plan)
        row, (directory, turns, _) = table[title]
        if report["game_seconds"] != build["seconds"] or row["seed"] != plan["seeds"][title]:
            raise ValueError("The compared boards or clocks differ")
        reports[host] = report
        prefixes[host] = {turn["frame"]: turn for turn in turns if turn["seconds"] <= 12}
        files[host] = directory / "opening"
    if reports["local"]["installed_agent"] != reports["kaggle"]["installed_agent"]:
        raise ValueError("The installed participants differ")
    frames = []
    for frame in sorted(prefixes["local"].keys() | prefixes["kaggle"].keys()):
        if not all(frame in prefix for prefix in prefixes.values()):
            raise ValueError("The first different decision follows a missing grid on one host")
        frames.append(frame)
        if action(prefixes["local"][frame]) != action(prefixes["kaggle"][frame]):
            break
    else:
        raise ValueError("The retained opening contains no different action")
    for prefix in prefixes.values():
        for before, after in zip(frames, frames[1:]):
            ack = prefix[after]["previous"]
            if (not ack.get("ok") or ack.get("error") or ack.get("dropped") or ack.get("replaced")
                    or ack.get("tool") != prefix[before]["tool"] or ack.get("frame") != after):
                raise ValueError("The shared action prefix contains an unconfirmed or interrupted program")
    current = frames[-1]
    images = {}
    for host, directory in files.items():
        images[host] = {}
        for frame in frames:
            path = directory / f"{frame:05d}.jpg"
            require(path, prefixes[host][frame]["image_sha256"])
            with Image.open(path) as image:
                images[host][frame] = (path.read_bytes(), image.size)
    sizes = {size for cameras in images.values() for _, size in cameras.values()}
    if len(sizes) != 1:
        raise ValueError("Different viewports cannot isolate a single picture")
    width, height = sizes.pop()
    arms = list(product(hosts, repeat=3))
    output.mkdir(parents=True, exist_ok=True)
    registration = dict(numbered=collection["numbered"], source=digest(Path(__file__)),
                        notebook=digest(book), runner=digest(runner), archive=collection["archive"],
                        game=title, seed=plan["seeds"][title], frames=frames, viewport=[width, height],
                        duration=build["seconds"], issue_frame=current,
                        sources={host: {"host": report["host"], "scores": digest(hosts[host] / "scores.json"),
                                 "prefix": [prefixes[host][f] for f in frames]} for host, report in reports.items()},
                        arms=[dict(prefix=a, current=b, receipts=c) for a, b, c in arms],
                        scope="Retained decision JPEGs and receipts. Intervening frame strips and held state "
                              "were not saved for this title and are empty in each controlled callback.")
    seal(output / "registration.json", registration)

    sys.path.insert(0, str(KIT))
    from gga import protocol, lockstep
    from gga.inputs import WATCHDOG_S
    from kaggle_evaluation.core import relay
    from kaggle_evaluation.gga_gateway import _serialize_tools

    tools = _serialize_tools(protocol.tools(width, height))
    info = dict(width=width, height=height, controls=fixture["controls"], description=fixture["description"],
                fps=plan["clock_hz"], grid_frames=plan["grid_frames"], watchdog_frames=lockstep.frames(WATCHDOG_S),
                max_steps=protocol.MAX_STEPS, max_keys=protocol.MAX_KEYS)
    results = []
    with TemporaryDirectory(prefix="pack-camera-probe-") as temp:
        scratch = Path(temp)
        sdk = scratch / "sdk"
        copy_sdk(KIT, sdk)
        for n, (prefix_host, current_host, receipt_host) in enumerate(arms):
            directory = scratch / f"server-{n}"
            directory.mkdir()
            replies = []
            with participant(runner, book, directory, sdk) as port:
                require(directory / "agent.py", reports["local"]["installed_agent"])
                client = relay.Client("127.0.0.1", ports=[port])
                try:
                    for frame in frames:
                        pixels = images[current_host if frame == current else prefix_host][frame][0]
                        turn = prefixes[receipt_host][frame]
                        observation = dict(frame=frame, image=pixels, elapsed_s=turn["seconds"],
                                           last_action=turn["previous"], frames=[], history=[], program=[],
                                           program_left_s=0., held=dict(keys=[], buttons=[], pointer=None),
                                           info=dict(info, remaining_s=build["seconds"] - turn["seconds"]))
                        reply = client.send("predict", dict(observation=observation, tools=tools))
                        if reply.get("meta", {}).get("error"):
                            raise ValueError(f"Participant callback failed: {reply['meta']['error']}")
                        protocol.validate(reply["tool"], reply["params"], width, height)
                        replies.append(action(reply))
                finally:
                    if client.channel is not None:
                        client.channel.close()
            results.append(dict(prefix=prefix_host, current=current_host, receipts=receipt_host,
                                decisions=replies, prefix_reproduced=all(a == action(prefixes["local"][f])
                                for a, f in zip(replies[:-1], frames[:-1], strict=True)),
                                current_matches_issuing_host=replies[-1] == action(prefixes[current_host][current])))
    result = dict(registration=digest(output / "registration.json"), replay_host=platform.platform(),
                  expected={h: action(p[current]) for h, p in prefixes.items()}, results=results)
    seal(output / "results.json", result)
    return result


def action(turn):
    return dict(tool=turn["tool"], params=turn["params"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("game")
    cli.add_argument("local", type=Path)
    cli.add_argument("case", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    measured = run(args.game, args.local.resolve(), args.case.resolve(), args.output.resolve())
    print([(r["prefix"], r["current"], r["receipts"], r["decisions"][-1]) for r in measured["results"]])
