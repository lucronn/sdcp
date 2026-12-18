"""Replay the original wire samples from all four Linux games with a warm tool catalog."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from time import thread_time_ns
from replay import module, wire


def run(kit, previous, archive, output):
    sys.path.insert(0, str(kit))
    import practice_tool_catalog as candidate

    old = module("previous_catalog", previous)
    games = {}
    with tarfile.open(archive) as tape:
        for item in tape.getmembers():
            parts = Path(item.name).parts
            assert len(parts) == 2
            raw = tape.extractfile(item).read()
            msg = old.proto.KaggleEvaluationRequest.FromString(raw)
            assert msg.name == "predict" and len(msg.args) == 1 and not msg.kwargs
            arg = old.serialization.deserialize(msg.args[0])
            obs, tools = arg["observation"], arg["tools"]
            assert obs["info"]["game_id"] == parts[0] and obs["frame"] == int(
                Path(parts[1]).stem
            )
            assert wire(old.stock(obs, tools)) == raw
            games.setdefault(parts[0], []).append((obs["frame"], raw, obs, tools))
    result = {}
    for game, cases in games.items():
        cases.sort(key=lambda case: case[0])
        timings = []
        for n in range(9):
            row = {}
            for label, implementation in (
                (("old", old), ("new", candidate))
                if n % 2 == 0
                else (("new", candidate), ("old", old))
            ):
                build = implementation.RequestBuilder().build
                assert wire(build(cases[0][2], cases[0][3])) == cases[0][1]
                times = []
                for _, raw, obs, tools in cases:
                    start = thread_time_ns()
                    message = build(obs, tools)
                    times.append(thread_time_ns() - start)
                    assert wire(message) == raw
                    del message
                row[label] = times
            timings.append(row)
        result[game] = dict(
            samples=[
                dict(frame=f, wire_bytes=len(raw), wire_sha256=sha256(raw).hexdigest())
                for f, raw, _, _ in cases
            ],
            cpu_ns=timings,
        )
    output.write_text(json.dumps(result, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
