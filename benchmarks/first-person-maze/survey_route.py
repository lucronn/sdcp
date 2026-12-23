"""Reproduce the notebook's route estimates from its public source and camera."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

SURVEY = "efa333054a6cf6d3301967b743b8fd4b0ea2939b8efd634aa215e0440461adb3"


def trace(source, notebook, game, *, closed_views=None):
    pin = sha256(notebook.read_bytes()).hexdigest()
    known = {SURVEY}
    for name in ("distant-build.json","optics-build.json","original-strip-build.json","lookout-build.json","remembered-build.json","settled-build.json","rotation-build.json","return-build.json"):
        builds = Path(__file__).with_name(name)
        if builds.is_file():
            known.add(json.loads(builds.read_bytes())["notebook"])
    result_build = Path(__file__).with_name("result-build.json")
    if result_build.is_file():
        known.update(record["notebook"] for record in json.loads(result_build.read_bytes())["builds"].values())
    for candidate in ("nearer-wall", "center-doorway", "floor-crop", "doorway-floor-crop", "opening-bounds", "sloping-doorway", "exhausted-map", "repeated-corridor", "passage-closures", "seen-junction"):
        build = Path(__file__).parent / candidate / "builds.json"
        if build.is_file():
            known.add(json.loads(build.read_bytes())["trial"]["notebook"])
    assert pin in known
    cells = {c["id"]: "".join(c["source"]) for c in json.loads(notebook.read_bytes())["cells"]}
    for name in ("corridor","agent"):
        assert cells[name] == f"%%writefile {name}.py\n" + (source/(name+".py")).read_text()
    sys.path.insert(0,str(source))
    import agent
    from agent import game_thumbnail
    from corridor import CorridorPlayer

    practice = json.loads((game/"practice.json").read_bytes())
    assert practice["notebook_sha256"] == pin
    packets = json.loads((game/"pictures.json").read_bytes())
    turns = [json.loads(line) for line in (game/"turns.jsonl").read_bytes().splitlines()]
    info = packets[0]["info"]
    route = CorridorPlayer()
    options = {"depth_crop":agent.game_thumbnail_region} if hasattr(agent,"game_thumbnail_region") else {}
    explorer = route.explorer
    walked = 0
    previous = None
    positions, changes = [], []
    @lru_cache(maxsize=16)
    def picture(key):
        data = (game/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data
    for packet,turn in zip(packets,turns,strict=True):
        assert packet["frame"] == turn["frame"] and packet["image"] == turn["image_sha256"]
        jpeg = picture(packet["image"])
        recent = [(t,picture(key)) for t,key in packet["recent"]] if hasattr(explorer,"camera_checks") else ()
        obs = SimpleNamespace(elapsed_s=packet["seconds"], info=info, image=jpeg, last_action=turn["previous"],
                              frame=packet["frame"], held=packet["held"], frames=recent)
        if closed_views is not None:
            closed_before = set(explorer.closed)
            bearing = explorer.facing
        assert route.decide(obs,game_thumbnail,**options) == (turn["tool"], turn["params"]), packet["frame"]
        if closed_views is not None and explorer.closed != closed_before:
            for edge in sorted(explorer.closed - closed_before):
                closed_views.append({"seconds": obs.elapsed_s, "frame": obs.frame, "image": packet["image"],
                                     "point": list(explorer.point), "bearing": bearing, "edge": edge})
        state = explorer.phase if explorer.active else "fallback"
        if state != previous:
            changes.append({"seconds":obs.elapsed_s,"phase":state,"picture":packet["image"]})
            previous = state
        if explorer.settled_moves > walked:
            walked = explorer.settled_moves
            # The image records arrival. facing may already describe a turn issued at this decision.
            positions.append({"seconds":obs.elapsed_s,"local_position":list(explorer.point),
                              "bearing":explorer.facing,"picture":packet["image"]})
    result = {"matching_decisions":len(turns),"notebook":pin,"phases":changes,
            "measured_quarter_turn_frames":explorer.quarter,
            "pictured_initial_opening_width":explorer.pitch,"last_speed":explorer.speed,
            "accepted_forward_intervals":walked,"distinct_estimated_positions":len(
                {(0,0)} | {tuple(r["local_position"]) for r in positions}),
            "positions":positions}
    if hasattr(explorer,"corridor_width"):
        result["corridor_width_from_wall_planes"] = explorer.corridor_width
    if hasattr(explorer,"strip_checks"):
        result["original_strip_checks"] = explorer.strip_checks
        result["original_strip_confirmed"] = explorer.strip_confirmed
    if hasattr(explorer,"seek_pulses"):
        result["initial_look_pulses"] = explorer.seek_pulses
    if hasattr(explorer,"avoided_side_looks"):
        result["avoided_side_looks"] = explorer.avoided_side_looks
    if hasattr(explorer,"camera_checks"):
        result["held_key_waits"] = explorer.held_waits
        result["release_camera_comparisons"] = explorer.camera_checks
        result["moving_camera_waits"] = explorer.camera_waits
    if hasattr(explorer,"used_returning_width"):
        result["width_from_returned_sides"] = explorer.used_returning_width
        result["native_speed_calibration_frames"] = explorer.resolved_scale_frames
    if hasattr(explorer,"extra_width_looks"):
        result["extra_width_observations"] = explorer.extra_width_looks
    return result


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("source","notebook","game"):
        cli.add_argument(key,type=lambda value: Path(value).resolve())
    args=cli.parse_args()
    print(json.dumps(trace(args.source,args.notebook,args.game),indent=2))
