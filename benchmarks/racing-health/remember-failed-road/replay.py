"""Run one installed participant on each original observation and find its first changed control."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visible-cap"))
from race_packets import CATALOG, restore


def read(path):
    return json.loads(path.read_bytes())


def replay(folder, agent, role):
    @lru_cache(maxsize=32)
    def jpeg(key):
        data = (folder/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    player = agent.Agent()
    catalog = None
    different = []
    recognized = []
    losses = []
    current = {}
    packets = (folder/"packets.jsonl").read_bytes().splitlines()
    turns = (folder/"turns.jsonl").read_bytes().splitlines()
    with ExitStack() as stack:
        if role == "trial":
            observe = agent.FailedRoadApproaches.observe
            finish = agent.FailedRoadApproaches.finish
            known = []

            def on_road(memory, obs, car, marks, speed):
                answer = observe(memory, obs, car, marks, speed)
                if answer:
                    states = tuple(memory.recent)[-2:]
                    earlier = next((entries[states] for entries in reversed(known) if states in entries),None)
                    assert earlier is not None and earlier < obs.frame
                    current.update(earlier_frame=earlier, frame=obs.frame, car=car, marks=sorted(marks), speed=speed)
                    recognized.append([earlier,obs.frame])
                return answer

            def on_result(memory, obs, confirmed):
                valid = confirmed and obs is not None and memory.continuous(obs) and len(memory.recent) >= 2
                if valid:
                    states = tuple(memory.recent)
                    cadence = obs.info["grid_frames"]
                    frames = range(obs.frame-cadence*(len(states)-1),obs.frame,cadence)
                    known.append(dict(zip(zip(states,states[1:]),frames,strict=True)))
                    known[:] = known[-3:]
                    losses.append(dict(frame=obs.frame,measurements=len(states)))
                return finish(memory,obs,confirmed)

            stack.enter_context(patch.object(agent.FailedRoadApproaches,"observe",on_road))
            stack.enter_context(patch.object(agent.FailedRoadApproaches,"finish",on_result))
        for p,t in zip(packets,turns,strict=True):
            row, turn = json.loads(p),json.loads(t)
            assert row["frame"] == turn["frame"]
            catalog = row.get(CATALOG,catalog)
            obs = SimpleNamespace(**restore(row,catalog,jpeg))
            current = {}
            move = player.step(obs,catalog)
            chosen, actual = [move.tool,move.params], [turn["tool"],turn["params"]]
            if chosen != actual:
                if role == "release":
                    raise ValueError(f"The selected contestant differs at {obs.frame}")
                assert current
                different.append(dict(**current,seconds=obs.elapsed_s,image=row["image"],recorded=actual,replayed=chosen))
    return dict(turns=len(turns),seed=read(folder/"practice.json")["seed"],
                observed_result_cards=losses,recognized=recognized,differences=different)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","kit","archives","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("role",choices=("release","trial"))
    args=cli.parse_args()
    sys.path[:0]=[str(args.source.resolve()),str(args.kit.resolve())]
    import agent
    ids = read(HERE/"builds.json")
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==ids[args.role]["agent"]
    records={}
    for name in ("corner2","loop3","width06"):
        folder=args.archives/name/(name+"-release")
        row=replay(folder,agent,args.role)
        assert row["turns"]==599
        records[name]=row
        print(name,"matches",len(row["recognized"]),"changed",len(row["differences"]),
              "first",next(iter(row["differences"]),{}).get("frame"),flush=True)
    args.output.write_text(json.dumps(records,indent=2)+"\n")
