"""Recheck the real 63-move camera stream with the optional puzzle library absent."""

import argparse
import json
import shutil
import sys
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


def verify(game, package, kit, keyboard):
    # Keep the selected six helpers. Omit only the new, optional library.
    screenshot = run_path(
        str(keyboard.parents[1] / "unfamiliar-paddle/camera_replay.py")
    )["camera_turns"]
    builds = json.loads((Path(__file__).with_name("builds.json")).read_bytes())
    listening = json.loads((game / "notebook/listening.json").read_bytes())
    if listening["notebook_sha256"] != builds["selected"]["notebook"]:
        raise ValueError("Supply the selected participant's original game stream.")
    with TemporaryDirectory() as temp:
        source = Path(temp) / "source"
        shutil.copytree(
            package / "installed",
            source,
            ignore=shutil.ignore_patterns("fifteen_walk_v1.so", "__pycache__", "tests"),
        )
        assert (
            sha256((source / "agent.py").read_bytes()).hexdigest()
            == builds["trial"]["agent"]
        )
        helpers = sorted(x.name for x in source.glob("*.so"))
        assert len(helpers) == 6
        sys.path[:0] = [str(kit), str(source)]
        from kaggle_evaluation.core.relay import Client
        from kaggle_evaluation.gga import gga_inference_server as server
        from kaggle_evaluation.gga_gateway import _parse_action

        server._agent = server._load_agent(source)
        assert sys.modules[server.AGENT_MODULE_NAME].native_fifteen_search() is None
        count = len(json.loads((game / "pictures.json").read_bytes()))
        n = arrows = 0
        for turn, _, obs, tools, _ in screenshot(
            game, count, partial(Client.serialize_request, None)
        ):
            reply = server.predict({"observation": obs, "tools": tools})
            if (reply.get("meta") or {}).get("error") or list(_parse_action(reply)) != [
                turn["tool"],
                turn["params"],
            ]:
                raise ValueError(
                    "Fallback differs from the selected player at frame "
                    + str(turn["frame"])
                )
            n += 1
            arrows += int(turn["tool"] == "press_key")
    return {
        "matching_decisions": n,
        "matching_arrows": arrows,
        "other_helpers": helpers,
        "candidate_notebook": builds["trial"]["notebook"],
        "original_notebook": listening["notebook_sha256"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "package", "kit", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument(
        "--keyboard", type=Path, default=Path(__file__).resolve().parent.parent
    )
    a = cli.parse_args()
    result = verify(a.game, a.package, a.kit, a.keyboard)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
