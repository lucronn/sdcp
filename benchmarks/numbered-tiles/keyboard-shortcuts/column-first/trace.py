"""Replay the original request bytes through the installed candidate and verify both routes."""

import json
import sys
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from time import process_time_ns
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]


def verify_route(board, route):
    board = list(board)
    gap = board.index(0)
    for cell in route:
        if not (
            0 <= cell < 16 and abs(cell // 4 - gap // 4) + abs(cell % 4 - gap % 4) == 1
        ):
            raise ValueError("Route contains a nonadjacent slide")
        board[gap], board[cell] = board[cell], 0
        gap = cell
    if board != [*range(1, 16), 0]:
        raise ValueError("The remaining route does not reach the pictured goal")


def replay(game, source, kit, *, hosted=None):
    pin = json.loads((HERE / "package.json").read_bytes())
    notebook = pin["notebook"]
    if hosted is not None:
        receipt = json.loads(hosted.read_bytes())
        if receipt["status"] != "COMPLETE" or receipt["release_notebook"] != notebook:
            raise ValueError("The saved notebook receipt belongs to another release")
        notebook = receipt["returned_sha256"]
    if (
        sha256((source / "agent.py").read_bytes()).hexdigest() != pin["agent"]
        or json.loads((game / "notebook/listening.json").read_bytes())[
            "notebook_sha256"
        ]
        != notebook
    ):
        raise ValueError("Participant identity differs from the candidate")
    sys.path[:0] = [str(kit), str(source)]
    from kaggle_evaluation.core.relay import Client
    from kaggle_evaluation.gga import gga_inference_server as server
    from kaggle_evaluation.gga_gateway import _parse_action

    server._agent = server._load_agent(source)
    module = sys.modules[server.AGENT_MODULE_NAME]
    choose = module.column_first_route
    checks = []

    def observed(board, incumbent):
        start = process_time_ns()
        result = choose(board, incumbent)
        elapsed = process_time_ns() - start
        verify_route(board, incumbent)
        verify_route(board, result)
        checks.append(
            {
                "frame": turn["frame"],
                "picture": turn["image_sha256"],
                "board": board,
                "old_moves": len(incumbent),
                "new_moves": len(result),
                "changed": result is not incumbent,
                "comparison_cpu_ms": round(elapsed / 1e6, 3),
            }
        )
        return result

    restore = run_path(str(BENCH / "unfamiliar-paddle/camera_replay.py"))[
        "camera_turns"
    ]
    count = len(json.loads((game / "pictures.json").read_bytes()))
    matched = 0
    with patch.object(module, "column_first_route", observed):
        for turn, _, obs, tools, _ in restore(
            game, count, partial(Client.serialize_request, None)
        ):
            reply = server.predict({"observation": obs, "tools": tools})
            if (reply.get("meta") or {}).get("error") or list(_parse_action(reply)) != [
                turn["tool"],
                turn["params"],
            ]:
                raise ValueError(f"Candidate did not reproduce frame {turn['frame']}")
            matched += 1
    return {
        "matching_decisions": matched,
        "comparisons": checks,
        "shorter_routes": [r for r in checks if r["changed"]],
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("game", "source", "kit", "output"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("--hosted", type=Path, help="Verified receipt for the Kaggle-saved copy")
    args = cli.parse_args()
    report = replay(args.game, args.source, args.kit, hosted=args.hosted)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(
        report["matching_decisions"],
        [
            (r["frame"], r["old_moves"], r["new_moves"])
            for r in report["shorter_routes"]
        ],
    )
