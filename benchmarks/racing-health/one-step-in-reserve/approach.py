"""Reproduce the frozen player's crash and measure the last controllable picture."""
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from urllib.request import urlopen
from zipfile import Path as CameraPath, ZipFile

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent/"late-departures"
sys.path.insert(0, str(PREVIOUS))
from diagnose import load_policy, read, BASE, BENCH


def recording(manifest=PREVIOUS/"results/a/off_line-archive.json"):
    metadata = read(manifest)
    with urlopen(metadata["url"], timeout=120) as response:
        blob = response.read()
    assert sha256(blob).hexdigest() == metadata["sha256"]
    memory = BytesIO()
    with tarfile.open(fileobj=BytesIO(blob), mode="r:gz") as tar, ZipFile(memory,"w") as files:
        for member in tar:
            if member.name.startswith("selected/off_line/") and not member.isdir():
                files.writestr(member.name, tar.extractfile(member).read())
    return ZipFile(memory)


def impact(agent, player, obs):
    colors = agent.race_colors(agent.track_image(obs.image))
    x, y, health = agent.track_player(colors.car, colors.filled)
    fringe = agent.confirmed_road_edges(colors.hazards, colors.mixed)
    cadence = obs.info["grid_frames"]
    for f in range(obs.frame, obs.frame + cadence):
        x,y = agent.track_position_at_tick(x, y, obs.program, f)
    speed = player.race_scroll.speed
    shift = round(speed * (cadence + 1))
    landings = {}
    for key, dx, dy in (("wait",0,0), ("left",-1,0), ("right",1,0), ("up",0,-1), ("down",0,1)):
        cx = max(8, min(247, x + dx * agent.TRACK_SPEED))
        cy = max(8, min(249, y + dy * agent.TRACK_SPEED))
        row = cy - shift
        box = (cx-8, row-8, cx+9, row+9)
        landings[key] = dict(center=[cx,cy], box=box, orange=fringe.crop(box).histogram()[255])
    return dict(frame=obs.frame, image=sha256(obs.image).hexdigest(), program=obs.program,
                grid=cadence, speed=speed, first_tick=obs.frame+cadence+1, shift=shift,
                committed=[x,y], observed_fill=health, landings=landings)


def analyze(folder, selected, trial, kit):
    sys.path[:0] = [str(selected), str(kit)]
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    from race_score import read_race_score, read_racing_line

    for source, package in ((selected, BASE), (trial, HERE)):
        assert sha256((source/"agent.py").read_bytes()).hexdigest() == read(package/"package.json")["agent"]
    original = load_policy("selected_agent", selected)
    alternate = load_policy("reserve_agent", trial)
    owner = original.Agent()
    candidate = alternate.Agent()
    practice = read(folder/"practice.json")
    assert practice["notebook_sha256"] == read(BASE/"package.json")["notebook"]
    crash, = read(PREVIOUS/"results/a/selected-off_line.audit.json")["race"]["crashes"]
    serialize = partial(Client.serialize_request, None)
    camera = run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    first = None
    readings = []
    count = 0
    for turn, context, raw, tools, _ in camera["camera_turns"](folder, practice["steps"], serialize):
        obs = Observation(**raw)
        reply = owner.step(obs,tools)
        assert [reply.tool,reply.params] == [turn["tool"],turn["params"]]
        count += 1
        if first is None:
            new = candidate.step(Observation(**raw), tools)
            if [new.tool,new.params] != [reply.tool,reply.params]:
                first = impact(original, owner, obs)
                first.update(request=context["wire_sha256"], original=[reply.tool,reply.params],
                             reserve=[new.tool,new.params])
        grid = obs.info["grid_frames"]
        if obs.frame+grid+1 < crash["frame"] <= obs.frame+grid*2+1:
            readings.append(impact(original,owner,obs))
    assert count == 2999 and first is not None
    final, = readings
    pictures = {round(t*20):key for packet in read(folder/"pictures.json") for t,key in packet["recent"]}
    sequence = []
    for f in range(final["frame"], crash["frame"]+1):
        key = pictures[f]
        data = (folder/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        image = original.track_image(data)
        state, score = read_race_score(image)
        colors = original.race_colors(image)
        marks = [box for box in original.component_boxes(original.confirmed_road_edges(colors.hazards, colors.mixed))
                 if box[0] <= final["committed"][0] < box[2] and box[2]-box[0] >= 7]
        sequence.append(dict(frame=f,jpeg=key,screen=state,points=score,
                             stripe=read_racing_line(image) if state=="racing" else None, orange=marks))
    assert sequence[-1]["screen"] == "menu" and sequence[-1]["jpeg"] == crash["picture"]
    return dict(source=practice["notebook_sha256"], replayed=count, candidate=read(HERE/"package.json")["notebook"],
                first_change=first, last_decision=final, pictures=sequence)


if __name__ == "__main__":
    with recording() as files:
        view = CameraPath(files, at="selected/off_line/")
        print(json.dumps(analyze(view, *(Path(s).resolve() for s in sys.argv[1:])), indent=2))
