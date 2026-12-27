"""Check the on-camera steering before each different scoring interval on layout A."""
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from approach import HERE, PREVIOUS, BASE, BENCH, read, load_policy, recording
from zipfile import Path as CameraPath


def inspect(folder, source, earlier, kit):
    sys.path[:0] = [str(source), str(kit)]
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    from race_score import read_racing_line

    for src, package in ((source,BASE), (earlier,PREVIOUS)):
        assert sha256((src/"agent.py").read_bytes()).hexdigest() == read(package/"package.json")["agent"]
    assert read(folder/"practice.json")["notebook_sha256"] == read(BASE/"package.json")["notebook"]
    agent = load_policy("selected_driver", source)
    stripe = load_policy("stripe_driver", earlier)
    owner = agent.Agent()
    candidate = stripe.Agent()
    replay = run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    serialize = partial(Client.serialize_request, None)
    raw_course = agent.track_course
    decision = {}
    events = {}
    first_change = None
    count = 0

    def capture(line, hazards, pickups, player, obs, speed, **options):
        decision.update(car=player[:2], stripe_center=agent.scoring_stripe_center(line), speed=speed)
        return raw_course(line, hazards, pickups, player, obs, speed, **options)

    agent.track_course = capture
    for turn, context, raw, tools, _ in replay["camera_turns"](folder, 2999, serialize):
        obs = Observation(**raw)
        count += 1
        decision.clear()
        reply = owner.step(obs,tools)
        assert [reply.tool,reply.params] == [turn["tool"],turn["params"]]
        if first_change is None:
            alt = candidate.step(Observation(**raw),tools)
            if [alt.tool,alt.params] != [reply.tool,reply.params]:
                first_change = dict(frame=obs.frame, current=[reply.tool,reply.params], previous_trial=[alt.tool,alt.params])
        if reply.tool != "sequence" or "car" not in decision:
            continue
        if not any(k in ("ArrowLeft","ArrowRight") for step in reply.params["steps"] for k in step["keys"]):
            continue
        image = agent.track_image(obs.image)
        masks = agent.race_colors(image)
        conflict = stripe.conflicting_stripe(masks, decision["car"], obs, decision["speed"])
        events[obs.frame] = dict(**decision, frame=obs.frame, color=read_racing_line(image),
                                 jpeg=turn["image_sha256"], request=context["wire_sha256"],
                                 program=obs.program, steering=reply.params["steps"], conflicts=conflict)
    assert count == 2999
    differences = read(HERE/"results/a/stripe-difference.json")
    windows = []
    for interval in differences["intervals"]:
        tick = interval["first"]
        steering = [entry for frame,entry in events.items() if 5 <= tick-frame <= 8]
        windows.append(dict(interval=interval, controlling_turn=steering))
    return dict(matched_replies=count, first_change_with_prior_stripe_trial=first_change,
                all_conflicting_turns=[d["frame"] for d in events.values() if d["conflicts"]], windows=windows)


if __name__ == "__main__":
    with recording(HERE/"results/a/off_line-archive.json") as files:
        report = inspect(CameraPath(files,at="selected/off_line/"), *(Path(s).resolve() for s in sys.argv[1:]))
        print(json.dumps(report,indent=2))
