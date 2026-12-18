"""Replay the saved Linux opening through an executed contest notebook's full Agent.step."""

import json
import subprocess
import sys
import tarfile
from functools import wraps
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns, thread_time_ns


class Recorded:
    def __getattr__(self, name):
        raise KeyError("The recorded observation does not supply " + name)


class GameInfo(dict):
    def get(self, name, *default):
        return self[name]


def profile(module, jpeg, stages):
    def bracket(obj, attribute, label):
        original = getattr(obj, attribute)

        @wraps(original)
        def measured(*args, **kwargs):
            start = thread_time_ns()
            try:
                return original(*args, **kwargs)
            finally:
                stages[label] = stages.get(label, 0) + thread_time_ns() - start

        setattr(obj, attribute, measured)

    bracket(module, "dungeon_scene", "scene")
    bracket(jpeg, "read_rgb_source", "decode")
    for name in ("read_hud", "normalize", "read_tiles"):
        bracket(module.DungeonReadings, name, name)
    bracket(module.MazeTerrain, "resolve", "terrain")
    bracket(module.BloomChase, "decide", "chase")


def run_worker(runtime, official, evidence, diagnostics):
    sys.path[:0] = [str(runtime), str(official)]
    import agent
    import jpeg_rows
    from gga.protocol import Action
    from kaggle_evaluation.gga.gga_inference_server import _reconstruct_tools

    saved = json.loads((evidence / "linux-installation.json").read_bytes())
    fields = json.loads((evidence / "opening-fields.json").read_bytes())
    game_info = GameInfo(fields["info"])
    tools = _reconstruct_tools(fields["tools"])
    participant = agent.Agent()
    stages = {}
    if diagnostics:
        profile(agent, jpeg_rows, stages)
    rows = []
    with tarfile.open(evidence / "linux-maze-opening.tar.gz") as tape:
        pictures = {
            int(Path(m.name).stem): tape.extractfile(m).read()
            for m in tape.getmembers()
        }
    assert sorted(pictures) == list(range(4, 65, 4))
    for t in saved["turns"]:
        frame = t["frame"]
        if frame not in pictures:
            break
        photo = pictures[frame]
        assert sha256(photo).hexdigest() == t["image_sha256"]
        obs = Recorded()
        obs.frame, obs.image, obs.elapsed_s = frame, photo, t["seconds"]
        obs.last_action = t["previous"]
        obs.info = GameInfo(game_info, fps=t["fps"], grid_frames=t["grid_frames"])
        stages.clear()
        start = perf_counter_ns()
        cpu = thread_time_ns()
        result = participant.step(obs, tools)
        used = thread_time_ns() - cpu
        elapsed = perf_counter_ns() - start
        assert isinstance(result, Action) and (result.tool, result.params) == (
            t["tool"],
            t["params"],
        )
        row = dict(
            frame=frame,
            image=t["image_sha256"],
            tool=result.tool,
            params=result.params,
            cpu_ns=used,
            wall_ns=elapsed,
        )
        if diagnostics:
            row["stages_ns"] = dict(stages)
            row["remainder_ns"] = used - sum(
                stages.get(k, 0) for k in ("scene", "terrain", "chase")
            )
            assert row["remainder_ns"] >= 0
            scene = participant.dungeon.last_scene
            if scene:
                row["cells"] = "".join(scene[0])
                row["hud"] = scene[1]
                row["board"] = sha256(
                    participant.dungeon.readings.terrain_view[1].tobytes()
                ).hexdigest()
                row["levels"] = sha256(
                    b"".join(participant.dungeon.readings.levels)
                ).hexdigest()
        rows.append(row)
    assert len(rows) == 16
    return rows


def compare(parent, candidate, official, evidence, output):
    def sample(directory, diagnostics):
        args = [
            sys.executable,
            str(Path(__file__).resolve()),
            "worker",
            str(directory),
            str(official),
            str(evidence),
            str(int(diagnostics)),
        ]
        return json.loads(subprocess.check_output(args))

    stages = {
        key: sample(directory, True)
        for key, directory in (("parent", parent), ("candidate", candidate))
    }
    assert [
        {
            k: r.get(k)
            for k in (
                "frame",
                "image",
                "tool",
                "params",
                "board",
                "cells",
                "levels",
                "hud",
            )
        }
        for r in stages["parent"]
    ] == [
        {
            k: r.get(k)
            for k in (
                "frame",
                "image",
                "tool",
                "params",
                "board",
                "cells",
                "levels",
                "hud",
            )
        }
        for r in stages["candidate"]
    ]
    pairs = []
    for index in range(9):
        order = (("parent", parent), ("candidate", candidate))
        if index % 2:
            order = order[::-1]
        pairs.append({key: sample(directory, False) for key, directory in order})
    data = dict(
        diagnostics=stages,
        pairs=pairs,
        source={
            key: sha256((directory / "agent.py").read_bytes()).hexdigest()
            for key, directory in (("parent", parent), ("candidate", candidate))
        },
    )
    output.write_text(json.dumps(data, separators=(",", ":")) + "\n")


def fields_from_request(official, archive):
    sys.path.insert(0, str(official))
    from kaggle_evaluation.core import serialization

    with tarfile.open(archive) as tape:
        raw = tape.extractfile("blarglike/4.pb").read()
    request = serialization.kaggle_evaluation_proto.KaggleEvaluationRequest.FromString(
        raw
    )
    assert request.name == "predict" and len(request.args) == 1 and not request.kwargs
    packet = serialization.deserialize(request.args[0])
    observation = packet["observation"]
    assert observation["frame"] == 4 and observation["info"]["game_id"] == "blarglike"
    info = {
        key: observation["info"][key]
        for key in ("description", "controls", "width", "height")
    }
    return {
        "wire_sha256": sha256(raw).hexdigest(),
        "info": info,
        "tools": packet["tools"],
    }


if __name__ == "__main__":
    if sys.argv[1] == "fields":
        print(
            json.dumps(
                fields_from_request(*map(Path, sys.argv[2:])), separators=(",", ":")
            )
        )
    elif sys.argv[1] == "worker":
        print(json.dumps(run_worker(*map(Path, sys.argv[2:5]), bool(int(sys.argv[5])))))
    else:
        compare(*map(Path, sys.argv[1:]))
