"""Retain the first delivered picture at or after each scheduled HUD sample."""
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
base = run_path(str(Path(os.environ.get("CAVE_SPEND_OBSERVER", HERE.parent / "cave-building-spend/observe.py"))))
watch_orders = base["watch"]

def watch(agent, folder):
    agent = watch_orders(agent, folder)
    ordinary = agent.step
    sample_dir = folder.parent / "samples"
    sample_dir.mkdir()
    next_sample = 5.0

    def step(obs, tools):
        nonlocal next_sample
        action = ordinary(obs, tools)
        if obs.elapsed_s >= next_sample:
            (sample_dir / f"{obs.frame:05d}.jpg").write_bytes(obs.image)
            while next_sample <= obs.elapsed_s:
                next_sample += 10
        return action

    agent.step = step
    return agent

if __name__ == "__main__":
    # The practice runner starts this same observer again in its serving process.
    main = base["main"]
    main.__globals__.update(watch=watch, __file__=__file__)
    main()
