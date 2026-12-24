"""Count JPEG decodes and orange-box measurements needed to make the same live steering replies."""

from argparse import ArgumentParser
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from practice_pair import HERE, HEALTH, prepare, read
from race_archives import unpack_archive

sys.path.insert(0, str(HEALTH / "two-crashes-on-606925"))
from other_roads import corner
from original import CATALOG, restore, rows


def count(race, source, kit, role):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    wanted = read(HERE / "builds.json")[role]["agent"]
    if sha256(Path(agent.__file__).read_bytes()).hexdigest() != wanted:
        raise ValueError("Unexpected driver")
    applied = agent.Agent()
    catalog = None
    digest = sha256()
    mismatches = []
    counters = {"track_image": 0, "road_marks": 0}

    def counted(name, original):
        def call(*args, **kwargs):
            counters[name] += 1
            return original(*args, **kwargs)

        return call

    @lru_cache(maxsize=48)
    def jpeg(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("Corrupt picture")
        return raw

    turns = rows(race / "turns.jsonl")
    with ExitStack() as stack:
        for name in counters:
            stack.enter_context(
                patch.object(agent, name, counted(name, getattr(agent, name)))
            )
        for turn, packet in zip(turns, rows(race / "packets.jsonl"), strict=True):
            catalog = packet.get(CATALOG, catalog)
            obs = SimpleNamespace(**restore(packet, catalog, jpeg))
            action = applied.step(obs, catalog)
            reply = [action.tool, action.params]
            if role == "release":
                event = corner(agent, obs, applied.race_scroll, action)
                if event:
                    side = [event["side"]]
                    down = ["ArrowDown"]
                    reply = [
                        "sequence",
                        {"steps": agent.race_key_steps([side, side, down, down])},
                    ]
            digest.update(
                json.dumps(
                    [obs.frame, *reply], sort_keys=True, separators=(",", ":")
                ).encode()
                + b"\n"
            )
            if reply != [turn["tool"], turn["params"]]:
                mismatches.append(obs.frame)
    return dict(
        turns=len(turns),
        actions_sha256=digest.hexdigest(),
        different_from_recorded=mismatches,
        **counters,
    )


def compare(archives, source, kit):
    group = read(HERE / "measurements.json")["qualification"]["chosen"]["width05"]
    entry = read(HERE / "archives.json")[group]["width05"]
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        players = tmp / "players"
        prepare(players, source, kit)
        folder = tmp / "width05"
        unpack_archive(entry, archives / entry["asset"], folder)
        data = {}
        for role in ("release", "trial"):
            cmd = [
                sys.executable,
                __file__,
                "--count",
                folder / "width05-trial",
                players / role,
                kit,
                role,
            ]
            data[role] = json.loads(subprocess.check_output(cmd))
        a, b = data["release"], data["trial"]
        if (
            a["actions_sha256"] != b["actions_sha256"]
            or a["different_from_recorded"]
            or b["different_from_recorded"]
            or a["turns"] != b["turns"]
        ):
            raise ValueError(
                "The standalone rule and integrated player did not reproduce the live candidate"
            )
        return dict(archive=entry["sha256"], standalone=a, integrated=b)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--count"]:
        print(
            json.dumps(count(*(Path(x).resolve() for x in sys.argv[2:5]), sys.argv[5]))
        )
    else:
        cli = ArgumentParser(description=__doc__)
        for name in ("archives", "source", "kit"):
            cli.add_argument(name, type=Path)
        cli.add_argument("--write", action="store_true")
        args = cli.parse_args()
        data = compare(
            args.archives.resolve(), args.source.resolve(), args.kit.resolve()
        )
        path = HERE / "reader-work.json"
        if args.write:
            path.write_text(json.dumps(data, indent=2) + "\n")
        elif data != read(path):
            raise ValueError("The measured reader counts differ")
        print(data)
