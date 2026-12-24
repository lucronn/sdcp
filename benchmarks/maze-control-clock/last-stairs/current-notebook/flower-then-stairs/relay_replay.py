"""Time the frozen maze participant on the pictured decision that preceded the five-turn gap."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from replay_controls import replay


def measure(source, kit, recording, frame):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    with (recording / "turns.jsonl").open() as stream:
        rows = [row for row in map(json.loads, stream) if row["frame"] <= frame]
    if [row["frame"] for row in rows] != list(range(4, frame + 1, 4)):
        raise ValueError("The recording must contain the whole original prefix through the measured turn")
    selected = json.loads((HERE / "builds.json").read_bytes())["release"]
    practice = json.loads((recording / "practice.json").read_bytes())
    identity = sha256((source / "agent.py").read_bytes()).hexdigest()
    if identity != selected["agent"] or practice["notebook_sha256"] != selected["notebook"]:
        raise ValueError("The supplied participant differs from the frozen control")
    original = agent.Agent.step
    timing = {}

    def observe(self, packet, tools):
        if packet.frame != frame:
            return original(self, packet, tools)
        wall, cpu = perf_counter_ns(), process_time_ns()
        action = original(self, packet, tools)
        timing.update(cpu_ns=process_time_ns()-cpu, wall_ns=perf_counter_ns()-wall)
        return action

    with TemporaryDirectory() as directory:
        prefix = Path(directory)
        (prefix / "turns.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        (prefix / "practice.json").symlink_to(recording / "practice.json")
        (prefix / "decision-pictures").symlink_to(recording / "decision-pictures", target_is_directory=True)
        with patch.object(agent.Agent, "step", observe):
            result = replay(source, kit, prefix)
    if result["first_change"] is not None or result["matched_before_change"] != len(rows) or not timing:
        raise ValueError("The participant did not reproduce every move through the reported turn")
    last = rows[-1]
    return {"frame": frame, "picture": last["image_sha256"], "reproduced_decisions": len(rows),
            "agent": identity, "tool": last["tool"], "params": last["params"], **timing}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "recording"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--frame", type=int, required=True)
    args = parser.parse_args()
    print(json.dumps(measure(args.source.resolve(), args.kit.resolve(), args.recording.resolve(), args.frame)))
