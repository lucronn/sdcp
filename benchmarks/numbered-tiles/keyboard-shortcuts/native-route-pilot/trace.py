"""Reproduce each original camera request and check both candidate routes to the goal."""

import argparse
import json
import sys
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from time import process_time_ns
from unittest.mock import patch


def replay(game, package, kit, keyboard, *, builds=None, role="trial"):
    source = package / "installed"
    if builds is None:
        builds = Path(__file__).resolve().parent / "builds.json"
    pin = json.loads(builds.read_bytes())[role]
    receipt = json.loads((game / "notebook/listening.json").read_bytes())
    if (
        sha256((source / "agent.py").read_bytes()).hexdigest() != pin["agent"]
        or receipt["notebook_sha256"] != pin["notebook"]
    ):
        raise ValueError(
            f"The recorded player or installed source differs from the {role} build"
        )
    sys.path[:0] = [str(kit), str(source)]
    from kaggle_evaluation.core.relay import Client
    from kaggle_evaluation.gga import gga_inference_server as server
    from kaggle_evaluation.gga_gateway import _parse_action

    server._agent = server._load_agent(source)
    module = sys.modules[server.AGENT_MODULE_NAME]
    search = module.bounded_fifteen_route
    verify = run_path(str(keyboard / "column-first/trace.py"))["verify_route"]
    restore = run_path(str(keyboard.parents[1] / "unfamiliar-paddle/camera_replay.py"))[
        "camera_turns"
    ]
    checks = []
    short_plans = 0

    def observed(board, fallback):
        nonlocal short_plans
        start = process_time_ns()
        chosen = search(board, fallback)
        ms = (process_time_ns() - start) / 1e6
        verify(board, fallback)
        verify(board, chosen)
        if len(fallback) < 2:
            if chosen is not fallback:
                raise ValueError("A zero- or one-move finish changed in replay")
            short_plans += 1
            return chosen
        checks.append(
            {
                "frame": turn["frame"],
                "picture": turn["image_sha256"],
                "board": board,
                "old_moves": len(fallback),
                "new_moves": len(chosen),
                "changed": chosen is not fallback,
                "comparison_cpu_ms": round(ms, 3),
            }
        )
        return chosen

    matched = 0
    count = len(json.loads((game / "pictures.json").read_bytes()))
    with patch.object(module, "bounded_fifteen_route", observed):
        for turn, _, obs, tools, _ in restore(
            game, count, partial(Client.serialize_request, None)
        ):
            reply = server.predict({"observation": obs, "tools": tools})
            if (reply.get("meta") or {}).get("error") or list(_parse_action(reply)) != [
                turn["tool"],
                turn["params"],
            ]:
                raise ValueError(
                    f"The {role} build did not reproduce frame " + str(turn["frame"])
                )
            matched += 1
    return {
        "matching_decisions": matched,
        "plans_too_short_to_search": short_plans,
        "comparisons": checks,
        "shorter_routes": [c for c in checks if c["changed"]],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "package", "kit", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument(
        "--keyboard", type=Path, default=Path(__file__).resolve().parent.parent
    )
    a = cli.parse_args()
    result = replay(a.game, a.package, a.kit, a.keyboard.resolve())
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
