"""Replay complete notebook callbacks on the original Linux observations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time


def replay(source, kit, episode, *, trace=False):
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    import flash_sequence
    from gga.protocol import Observation

    lights, controls, timings = [], [], []
    decodes = 0
    if trace:
        original_thumbnail = flash_sequence.thumbnail
        original_observe = flash_sequence.FlashSequence.observe

        def counted(image):
            nonlocal decodes
            decodes += 1
            return original_thumbnail(image)

        def observed(player, seconds, values):
            original_observe(player, seconds, values)
            lights.append((seconds, values, player.phase))

        flash_sequence.thumbnail = counted
        flash_sequence.FlashSequence.observe = observed

    packets = json.loads((episode / "pictures.json").read_bytes())
    turns = [json.loads(line) for line in (episode / "turns.jsonl").read_bytes().splitlines()]
    images = {p.stem: p.read_bytes() for p in (episode / "pictures").glob("*.jpg")}
    assert all(sha256(data).hexdigest() == key for key, data in images.items())
    metadata = json.loads((episode / "practice.json").read_bytes())
    info = packets[0]["info"]
    agent = Agent()
    for packet, expected in zip(packets, turns, strict=True):
        now = packet["seconds"]
        assert not packet.get("history")
        # Fresh wire bytes make Python compute each nonconsecutive cache lookup's hash.
        frames = [(t, memoryview(images[key]).tobytes()) for t, key in packet["recent"]]
        obs = Observation(image=memoryview(images[packet["image"]]).tobytes(), elapsed_s=now,
                          info={**info, "remaining_s": metadata["game_s"] - now},
                          frames=frames, held=packet["held"], last_action=expected["previous"], frame=packet["frame"])
        before = time.thread_time_ns()
        action = agent.step(obs, None)
        after = time.thread_time_ns()
        if (action.tool, action.params) != (expected["tool"], expected["params"]):
            raise ValueError(f"Move differed from the original at frame {packet['frame']}")
        timings.append(after - before)
        controls.append((action.tool, action.params))
    assert len(controls) == 149
    if trace:
        assert len(lights) == 596 and decodes > 0
        return {"lights": lights, "controls": controls, "thumbnail_decodes": decodes}
    return {"turn_cpu_ns": timings, "total_cpu_ns": sum(timings)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "kit", "episode", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--trace", action="store_true")
    args = cli.parse_args()
    result = replay(args.source.resolve(), args.kit.resolve(), args.episode.resolve(), trace=args.trace)
    args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")
