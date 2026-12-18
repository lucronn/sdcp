"""Watch the contestant's own build orders beside independent organizer practice records."""

import argparse
import json
import os
import runpy
import sys
from dataclasses import asdict
from datetime import date
from functools import wraps
from hashlib import sha256
from pathlib import Path


def watch(agent, folder):
    keep_site_pictures = os.environ.get("SDCP_BUILD_SITE_PICTURES") == "1"
    folder.mkdir()
    pictures = folder / "pictures"
    pictures.mkdir()
    rows = (folder / "policy.jsonl").open("x", buffering=1)
    cls = type(agent.cave)
    read = cls.read_balances
    original = agent.step
    balances = []
    offered = set()

    @wraps(read)
    def measured(instance, picture):
        result = read(instance, picture)
        balances.append(result)
        return result

    cls.read_balances = measured

    def order(manager):
        return asdict(manager.order) if manager.order else None

    def step(obs, tools):
        balances.clear()
        manager = agent.cave
        before, existing = order(manager), set(manager.built)
        action = original(obs, tools)
        manager = agent.cave
        after = order(manager)
        added = sorted(manager.built - existing)
        if obs.elapsed_s == 0 or not manager.active:
            offered.clear()
        if (
            action.tool == "press_key"
            and action.params.get("key") == "q"
            and after
            and after["action"] == "build"
        ):
            offered.add(tuple(after["point"]))
        visit = (
            action.tool == "move"
            and after
            and after["action"] == "inspect site"
            and tuple(after["point"]) in offered
        )
        picture = None
        if (
            added
            or visit
            or (before and before["action"] == "build")
            or (after and after["action"] == "build")
            or (keep_site_pictures and before and before["action"] == "inspect site")
        ):
            picture = sha256(obs.image).hexdigest()
            dest = pictures / (picture + ".jpg")
            if not dest.exists():
                dest.write_bytes(obs.image)
        row = {
            "frame": obs.frame,
            "seconds": obs.elapsed_s,
            "before": before,
            "after": after,
            "balances": balances,
            "added": added,
            "action": asdict(action),
            "receipt": obs.last_action,
            "held": obs.held,
            "visited_after_offer": bool(visit),
            "picture": picture,
        }
        rows.write(json.dumps(row, separators=(",", ":")) + "\n")
        return action

    agent.step = step
    return agent


def main():
    if sys.argv[1].startswith("--serve"):
        project = Path(os.environ["SDCP_BUILD_PROJECT"])
        sys.path[:0] = [str(project), os.environ["SDCP_BUILD_OFFICIAL"]]
        from kaggle_evaluation.gga import gga_inference_server

        loader = gga_inference_server._load_agent

        def observed(*args, **kwargs):
            return watch(loader(*args, **kwargs), Path(os.environ["SDCP_BUILD_TRACE"]))

        gga_inference_server._load_agent = observed
        runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")
        return

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "notebook", "output"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    parser.add_argument("practice_date", type=date.fromisoformat)
    parser.add_argument("--minutes", type=float, default=1)
    parser.add_argument("--site-pictures", action="store_true")
    args = parser.parse_args()
    sys.path[:0] = [str(args.project), str(args.official)]
    import practice_notebook

    practice_notebook.__file__ = __file__
    os.environ.update(
        SDCP_BUILD_PROJECT=str(args.project),
        SDCP_BUILD_OFFICIAL=str(args.official),
        SDCP_BUILD_TRACE=str(args.output / "policy"),
        SDCP_BUILD_SITE_PICTURES="1" if args.site_pictures else "0",
    )
    args.games = "cavebots"
    args.hash_frames = True
    args.profile_decisions = True
    args.reuse_tool_catalog = True
    args.cave_digs = True
    practice_notebook.practice(args, args.official)


if __name__ == "__main__":
    main()
