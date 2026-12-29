"""Recover the first changed gestures from the two authenticated SDK recordings."""
from argparse import ArgumentParser
from hashlib import sha256
from inspect import getsourcelines
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def camera(lab, game, role, card):
    folder = lab / "pairs" / (game + "-" + role)
    turns = folder / "turns.jsonl"
    for path in (folder / "pictures.json", folder / "camera-requests.jsonl", turns):
        assert digest(path) == card["evidence"][path.name]
    return [json.loads(line) for line in turns.read_bytes().splitlines()]


def measurements(actor, obs, catalog):
    """Collect only the detected regions and accepted motion fits during a replay."""
    import directed
    import targeting

    lines, start = getsourcelines(targeting.tracks)
    index, = (i for i, line in enumerate(lines) if "fits.append(" in line)
    track = targeting.tracks.__code__
    intercept = targeting.intercept.__code__
    search = targeting.complete_exclusions.__code__
    locate = directed.locate.__code__
    observed = dict(fits=[], endpoints=[])

    def observe(frame, event, result):
        code = frame.f_code
        if event == "call":
            if code in (locate, search, intercept):
                frame.f_trace_lines = False
                return observe
            if code is track and frame.f_back.f_code is intercept:
                return observe
            return None
        if code is track and event == "line" and frame.f_lineno == start + index:
            fit = frame.f_locals
            target = fit["sightings"] is frame.f_back.f_locals["sightings"]
            observed["fits"].append(dict(target=target, points=list(fit["points"]),
                                         velocity=(fit["vx"], fit["vy"]), diameter=fit["diameter"],
                                         forecast=(fit["aim_x"], fit["aim_y"]), delay=fit["delay"]))
        if event == "return":
            if code is locate and result:
                if frame.f_back.f_code is directed.DirectedDrag.decide.__code__:
                    observed["endpoints"].append(result)
                else:
                    observed["opening_pair"] = result
            if code is search and result:
                observed["strict"] = frame.f_locals["history"][::-1]
                observed["broader"] = frame.f_locals["expanded"][::-1]
                observed["protected"] = result[::-1]
            if code is intercept and result:
                observed["aim"] = result
                observed["frames"] = list(frame.f_locals["times"])
        return observe

    previous = sys.gettrace()
    try:
        sys.settrace(observe)
        reply = actor.step(obs, catalog)
    finally:
        sys.settrace(previous)
    return reply, observed


def recover(modules, lab, kit, reader):
    plan = json.loads((lab / "registration.json").read_bytes())
    result = json.loads((lab / "results.json").read_bytes())
    assert digest(lab / "registration.json") == result["registration"]
    for name, pin in plan["agents"]["trial"].items():
        assert digest(modules / name) == pin

    sys.path[:0] = [str(modules), str(kit)]
    import agent
    import directed
    import targeting
    from gga.protocol import Observation, tools, validate

    assert all(Path(m.__file__).resolve().parent == modules for m in (agent, directed, targeting))
    helper = run_path(str(reader), init_globals=dict(args=SimpleNamespace(lab=lab), Observation=Observation))
    packet = helper["packet"]
    readings = {}
    for key, limit in (("aim", 16), ("drag", 12)):
        cards = result["games"][key]["players"]
        for role in ("trial", "reference"):
            assert cards[role]["notebook"] == plan["books"][role]
        before = camera(lab, key, "reference", cards["reference"])
        after = camera(lab, key, "trial", cards["trial"])
        actor = agent.Agent()
        for i in range(limit // 4):
            old, new = before[i], after[i]
            frame = (i + 1) * 4
            now = packet(key, frame, "trial")
            prior = packet(key, frame, "reference")
            assert old["frame"] == new["frame"] == frame
            assert sha256(now.image).hexdigest() == new["image_sha256"] == old["image_sha256"]
            assert prior.frames == now.frames and prior.info == now.info and prior.held == now.held
            assert prior.program == now.program and now.last_action == new["previous"]
            size = now.info["width"], now.info["height"]
            catalog = tools(*size)
            if frame == limit:
                assert old["tool"] == "skip"
                action, scene = measurements(actor, now, catalog)
            else:
                assert (old["tool"], old["params"]) == (new["tool"], new["params"])
                action = actor.step(now, catalog)
            params = validate(action.tool, action.params, *size)
            assert (action.tool, params) == (new["tool"], new["params"])
        receipt = after[i + 1]["previous"]
        assert receipt["tool"] == new["tool"] and receipt["ok"] and receipt["frame"] == frame + 4
        if key == "aim":
            assert action.tool == "click" and scene["aim"] == (params["x"], params["y"])
            assert scene["frames"] == [13, 14, 15, 16]
            assert list(map(len, scene["strict"])) == [2, 3, 3, 2]
            assert list(map(len, scene["protected"])) == [3] * 4
            pick, = (fit for fit in scene["fits"] if fit["target"] and fit["forecast"] == scene["aim"])
            assert pick["delay"] == 4
            scene["selected"] = pick
        else:
            assert action.tool == "drag" and len(scene["endpoints"]) == 2
            assert scene["endpoints"][0] == ((params["x"], params["y"]), (params["x2"], params["y2"]))
            assert directed.same_pair(*scene["endpoints"])
            assert directed.same_pair(scene["opening_pair"], scene["endpoints"][0])
        readings[key] = dict(frame=frame, earlier=old["tool"], tool=action.tool, params=params,
                             image=new["image_sha256"], relay_ms=new["relay_ms"], receipt=receipt,
                             measurements=scene, points=cards["trial"]["events"])
    return dict(registration=result["registration"], notebook=plan["books"]["trial"], games=readings)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "lab", "kit", "reader"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(recover(**vars(cli.parse_args())), indent=2, allow_nan=False))
