"""Separate player construction from its first real step in a new process for each sample."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns, process_time_ns

HERE = Path(__file__).resolve().parent
MODES = ("base", "distance", "digits", "both", "release")


def read(path):
    return json.loads(path.read_bytes())


def clock():
    return perf_counter_ns(), process_time_ns()


def interval(start, end):
    return {name: round((b - a) / 1e6, 3)
            for name, a, b in zip(("wall_ms", "cpu_ms"), start, end, strict=True)}


def sample(game, baseline, trial, kit, mode):
    package = trial if mode == "release" else baseline
    pin = read((HERE if mode == "release" else HERE.parent)/"package.json")
    source = package/"installed"
    if (sha256((source/"agent.py").read_bytes()).hexdigest() != pin["agent"] or
            sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest() != pin["notebook"]):
        raise ValueError("Unexpected notebook or source")
    sys.path[:0] = [str(source), str(kit)]
    import agent
    from gga.protocol import Observation
    start = clock()
    player = agent.Agent()
    if mode in ("distance", "both"):
        agent.slide_walking_distances(4)
    if mode in ("digits", "both"):
        agent.number_models(4)
    ready = clock()
    view = read(game/"pictures.json")[0]
    with (game/"turns.jsonl").open() as records, (game/"camera-requests.jsonl").open() as requests:
        turn = json.loads(records.readline())
        request = json.loads(requests.readline())
    if not (turn["frame"] == view["frame"] == request["frame"] == 4 and turn["image_sha256"] == view["image"]):
        raise ValueError("Opening picture and decision differ")
    def jpg(key):
        raw = (game/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("Invalid original JPEG")
        return raw
    obs = Observation(image=jpg(view["image"]), elapsed_s=view["seconds"], held=view["held"], frame=view["frame"],
                      frames=[(t, jpg(k)) for t,k in view["recent"]], history=[(t,jpg(k)) for t,k in request["history"]],
                      **request["fields"])
    before = clock()
    action = player.step(obs, request["tools"])
    after = clock()
    if (action.tool, action.params) != (turn["tool"], turn["params"]):
        raise ValueError("The notebook made a different move")
    return dict(mode=mode, image=view["image"], first_action=[action.tool, action.params], notebook=pin["notebook"],
                startup=interval(start, ready), step=interval(before, after))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("game", "baseline", "trial", "kit"):
        cli.add_argument(arg, type=lambda p: Path(p).resolve())
    cli.add_argument("--mode", choices=MODES)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    paths = [args.game, args.baseline, args.trial, args.kit]
    if args.mode:
        print(json.dumps(sample(*paths, args.mode)))
    elif args.output:
        samples = []
        for repeat in range(len(MODES)):
            for mode in MODES[repeat:]+MODES[:repeat]:
                raw = subprocess.check_output([sys.executable, __file__, *paths, "--mode", mode])
                samples.append(json.loads(raw))
        medians = {mode:{part:{key:median(r[part][key] for r in samples if r["mode"] == mode)
                              for key in ("wall_ms", "cpu_ms")} for part in ("startup", "step")} for mode in MODES}
        args.output.write_text(json.dumps(dict(samples=samples, medians=medians), indent=2)+"\n")
        print(medians)
    else:
        cli.error("Specify --output for the complete measurement.")
