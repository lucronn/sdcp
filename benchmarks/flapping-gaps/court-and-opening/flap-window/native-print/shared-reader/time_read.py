"""Time a flight decision on original cameras starting from the preceding controller state."""
import copy
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[4]
WORDS=("game over!","game over","start game","play again","click to play","start")


def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def measure(previous, trial, kit, mac, linux):
    sys.path[:0]=[str(previous),str(kit),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    from flap_flight import FlapFlight
    control=load_module("timed_previous_flight_agent",previous/"agent.py")
    revised=load_module("timed_shared_flight_agent",trial/"agent.py")
    serialize=Client("127.0.0.1").serialize_request
    results={}
    for platform,root in (("mac",mac),("ubuntu",linux)):
        for case,checks in (("third-author-after",{12}),("last-author-after",{12,96,528})):
            folder=root/case
            policy=None
            for turn,context,observation,_,_ in camera_turns(folder,149,serialize):
                obs=SimpleNamespace(**observation)
                if policy is None:
                    policy=FlapFlight("Space",obs.info["controls"])
                tick=turn["frame"]
                if tick in checks:
                    label_counts=[]
                    for width in sorted({800,obs.info["width"]}):
                        img=control.game_thumbnail(obs.image,width)
                        reader=revised.shared_game_label_reader()
                        for word in WORDS:
                            old=control.locate_game_label(img,word)
                            new=reader(img,word)
                            if old!=new:
                                raise ValueError(f"Label changed at {case}/{tick} for {word}")
                            label_counts.append(old is not None)
                    samples={"previous":[],"trial":[]}
                    actions={}
                    for i in range(23):
                        for tag,module in ((("previous",control),("trial",revised)) if i%2==0
                                           else (("trial",revised),("previous",control))):
                            player=copy.deepcopy(policy)
                            start=perf_counter_ns()
                            cpu=process_time_ns()
                            reader=module.shared_game_label_reader() if tag=="trial" else module.locate_game_label
                            action=player.decide(obs,module.game_thumbnail,module.component_boxes,reader)
                            elapsed_cpu=(process_time_ns()-cpu)/1e6
                            elapsed_wall=(perf_counter_ns()-start)/1e6
                            if tag in actions and action!=actions[tag]:
                                raise ValueError("Control depends on timing")
                            actions[tag]=action
                            if i>=2:
                                samples[tag].append([elapsed_cpu,elapsed_wall])
                    assert actions["previous"]==actions["trial"]
                    med={k:{"cpu":median(v[0] for v in data),"elapsed":median(v[1] for v in data)}
                         for k,data in samples.items()}
                    results[f"{platform}/{case}/{tick}"]={"action":actions["trial"],"jpeg":turn["image_sha256"],
                        "wire":context["wire_sha256"],"label_checks":len(label_counts),"positive_checks":sum(label_counts),
                        "ms":med,"samples_cpu_elapsed_ms":samples}
                policy.decide(obs,control.game_thumbnail,control.component_boxes,control.locate_game_label)
                if tick==max(checks):break
    return results


if __name__=="__main__":
    print(json.dumps(measure(*map(Path,sys.argv[1:])),indent=2))
