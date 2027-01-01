"""Measure which public briefs can reach each fitted specialist and replay judge openings."""

import argparse
from dataclasses import asdict
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

import common as c
from grounded_opening import package


COMBINED = c.CAMPAIGN / "landing-and-puzzles/registration.json"
JAM_PLAN = c.RANKED / "open-jam-plan.json"
JAM_REGISTRY = "data/extra_games/games_extra.json"
HOSTED = c.JUDGE_ROOT / "participant-imports/hosted-gpu-v2/hosted"
OUTPUT = c.JUDGE_ROOT / "specialist-coverage"


def player_source(role):
    if role == "v5":
        return c.require(c.PARENT, c.V5), c.V5
    player = c.read(COMBINED)["participants"][role]
    return c.require(player["source"], player["sha256"]), player["sha256"]


def eligible(role, brief, width, height, tools):
    if role == "v5":
        return []
    from sdcp_tile_board import TileBoardPlayer
    from span_player import uses_pointer_span

    description, controls = brief["description"], brief["controls"]
    offered = {tool.name for tool in tools}
    matches = []
    if role == "four_specialists" and "click" in offered:
        from sdcp_puzzle_router import instructions, reveal_brief

        mine = reveal_brief(description, controls)
        sequence = instructions(description, controls) is not None
        if bool(mine) != sequence:
            matches.append("minefield" if mine else "sequence")
    # The notebook's tile gate also checks the viewport and offered input tool.
    tile = TileBoardPlayer(None)
    tile.new_brief((controls.lower(), description.lower(), width, height), tools)
    if tile.choices:
        matches.append("tiles")
    if "sequence" in offered and uses_pointer_span(controls, description):
        matches.append("landing")
    return matches


def opening(module, name, item, published, seconds, directory):
    from gga import protocol
    from kaggle_evaluation.gga import gga_inference_server as sdk

    with (directory / "turns.jsonl").open() as turns:
        first = json.loads(next(turns))
    if first["previous"] or first["fps"] != 20 or first["grid_frames"] != 4:
        raise ValueError(f"{name} differs from the registered opening conditions")
    jpeg = c.require(directory / "opening" / f"{first['frame']:05d}.jpg", first["image_sha256"]).read_bytes()
    with Image.open(BytesIO(jpeg)) as im:
        width, height = im.size
    info = dict(description=item["description"], controls=item["controls"], width=width, height=height,
                fps=first["fps"], grid_frames=first["grid_frames"], remaining_s=seconds-first["seconds"])
    if published:
        info["game_id"] = name
    sdk._agent = module.Agent()
    obs = dict(image=jpeg, elapsed_s=first["seconds"], frame=first["frame"], info=info, last_action={})
    reply = sdk.predict(dict(observation=obs, tools=[asdict(t) for t in protocol.tools(width, height)]))
    if reply["meta"].get("error"):
        raise ValueError(f"{name} callback failed: {reply['meta']['error']}")
    protocol.validate(reply["tool"], reply["params"], width, height)
    return dict(frame=first["frame"], camera=first["image_sha256"], tool=reply["tool"], params=reply["params"],
                puzzle_route=reply["meta"].get("puzzle_routing"))


def measure(role):
    sys.path.insert(0, str(c.SDK))
    from gga import protocol

    panel = HOSTED / "panel"
    verified = c.read(HOSTED / "verification.json")
    report = c.read(c.require(panel / "judge.json", verified["report_sha256"]))
    judge = c.read(c.require(c.JUDGE, report["registration_sha256"]))
    jam_path = c.RANKED / "open-jam-data/dataset-v3" / JAM_REGISTRY
    jam = c.read(c.require(jam_path, c.read(JAM_PLAN)["files"][JAM_REGISTRY]))
    book, fingerprint = player_source(role)
    public = set(judge["public_games"])
    if len(judge["registry"]["games"]) != verified["audited_games"] or verified["status"] != "COMPLETE":
        raise ValueError("The captured panel lacks a completed organizer receipt")
    rows = []
    cameras = {}
    with TemporaryDirectory() as tmp:
        module = package.load(book, fingerprint, Path(tmp))
        module.MANAGER.ready = lambda: False
        for corpus, registry in (("judge", judge["registry"]), ("open_jam", jam)):
            for name, item in sorted(registry["games"].items()):
                width, height = item.get("viewport") or registry["default_viewport"]
                routes = eligible(role, item, width, height, protocol.tools(width, height))
                if corpus == "judge":
                    cameras[name] = opening(module, name, item, name in public, report["requested_game_seconds"],
                                            panel / "games" / name)
                    if name in public and routes:
                        raise ValueError(f"Fitted brief overlaps a dedicated public game: {name}")
                rows.append(dict(corpus=corpus, game=name, eligible=routes))
    result = dict(role=role, notebook=fingerprint, judge=c.digest(c.JUDGE), open_jam=c.digest(jam_path),
                  hosted_panel=verified["kernel"], panel_report=verified["report_sha256"],
                  evaluator=c.digest(Path(__file__)), briefs=rows, opening_actions=cameras,
                  scope="Written eligibility on two public registries. Cold SDK calls on the sixteen recorded first pictures.")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    c.seal(OUTPUT / f"{role}.json", result)
    print(role, fingerprint[:12], [(r["game"], r["eligible"]) for r in rows if r["eligible"]], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("v5", "landing_and_tiles", "four_specialists"))
    measure(parser.parse_args().role)
