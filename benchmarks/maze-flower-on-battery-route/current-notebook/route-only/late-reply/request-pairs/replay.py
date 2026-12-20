"""Replay complete messages outside the game using the host's installed practice builder."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import tarfile
import time


def wire(message):
    return message.SerializeToString(deterministic=True)


def replay(project, kit, work):
    sys.path[:0] = [str(project), str(kit)]
    import practice_tool_catalog as builder

    capture = json.loads((work / "capture.json").read_bytes())
    assert sha256(Path(builder.__file__).read_bytes()).hexdigest() == capture["builder"]
    inputs = []
    with tarfile.open(work / "requests.tar.gz") as files:
        for m in files.getmembers():
            raw = files.extractfile(m).read()
            request = builder.proto.KaggleEvaluationRequest.FromString(raw)
            assert request.name == "predict" and len(request.args) == 1 and not request.kwargs
            data = builder.serialization.deserialize(request.args[0])
            obs, tools = data["observation"], data["tools"]
            frame = obs["frame"]
            assert m.name == f"{frame}.pb" and wire(request) == raw == wire(builder.stock(obs, tools))
            original = capture["samples"][str(frame)]
            assert len(raw) == original["bytes"] and sha256(raw).hexdigest() == original["sha256"]
            assert sha256(obs["image"]).hexdigest() == original["image"]
            inputs.append((frame, obs, tools, raw))
    assert len(inputs) == len(capture["samples"]) and inputs
    build = builder.RequestBuilder().build
    result = {}
    for frame, obs, tools, raw in inputs:
        assert wire(build(obs, tools)) == raw
        result[frame] = dict(wire_sha256=sha256(raw).hexdigest(), bytes=len(raw),
            field_sha256={k: sha256(wire(builder.serialization.serialize(v))).hexdigest()
                for k, v in obs.items()}, frames={k:len(obs[k]) for k in ("frames","history")},
            wall_ns=[], cpu_ns=[])
    for trial in range(21):
        for frame, obs, tools, raw in (inputs if trial % 2 == 0 else reversed(inputs)):
            start = time.perf_counter_ns()
            cpu = time.thread_time_ns()
            message = build(obs, tools)
            result[frame]["cpu_ns"].append(time.thread_time_ns() - cpu)
            result[frame]["wall_ns"].append(time.perf_counter_ns() - start)
            assert wire(message) == raw
            del message
    (work / "replay.json").write_text(json.dumps(dict(host=capture["host"], platform=platform.system(),
        builder=capture["builder"], passes=21, frames=result), indent=2)+"\n")


if __name__ == "__main__":
    replay(*(Path(x).resolve() for x in sys.argv[1:]))
