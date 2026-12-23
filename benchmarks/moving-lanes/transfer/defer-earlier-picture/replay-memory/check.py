"""Measure offline replay peak RSS and verify a damaged original never enters the player."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import resource
import runpy
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parents[1] / "multiple-frogs/replay.py"
ORIGINAL = "https://raw.githubusercontent.com/lucronn/sdcp/6bea835cb685f43e3c67e05a6dbe2ee4731c50ec/benchmarks/moving-lanes/transfer/multiple-frogs/replay.py"
SHA = "e828a35932736dd900206e648dc2469eab0eb7fca199d45fa0ef8203da8d1aeb"


def worker(script, source, kit, camera):
    run = runpy.run_path(str(script))["replay"]
    start = perf_counter()
    controls = run(source, kit, camera)
    elapsed = perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {"peak_rss_bytes":rss if sys.platform == "darwin" else rss * 1024,
            "replay_wall_s":elapsed, "controls":controls}


def damaged_camera(source, kit, camera, temp):
    root = temp / "damaged"
    (root / "pictures").mkdir(parents=True)
    packet = json.loads((camera/"pictures.json").read_bytes())[0]
    turn = (camera/"turns.jsonl").read_bytes().splitlines()[0]
    (root/"pictures.json").write_text(json.dumps([packet]))
    (root/"turns.jsonl").write_bytes(turn+b"\n")
    (root/"practice.json").write_bytes((camera/"practice.json").read_bytes())
    key = packet["image"]
    raw = (camera/"pictures"/(key+".jpg")).read_bytes()
    (root/"pictures"/(key+".jpg")).write_bytes(raw[:-1])
    result = subprocess.run([sys.executable, REPLAY,source,kit,root],capture_output=True,text=True)
    if not result.returncode or "Original JPEG differs from its recorded hash: "+key not in result.stderr:
        raise ValueError("Corrupted JPEG was not rejected for the expected reason")
    return key


def compare(source, kit, camera, previous=None):
    with TemporaryDirectory() as folder:
        temp = Path(folder)
        if previous is None:
            previous = temp / "original.py"
            with urlopen(ORIGINAL,timeout=60) as received:
                previous.write_bytes(received.read())
        assert sha256(previous.read_bytes()).hexdigest() == SHA
        samples = {"original":[], "bounded":[]}
        scripts = {"original":previous,"bounded":REPLAY}
        for pair in range(2):
            for role in (("original","bounded") if pair == 0 else ("bounded","original")):
                raw = subprocess.check_output([sys.executable,__file__,source,kit,camera,"--worker",scripts[role]])
                result = json.loads(raw)
                samples[role].append(result)
                print(role,result["controls"],result["peak_rss_bytes"],round(result["replay_wall_s"],2),
                      file=sys.stderr,flush=True)
        controls = all(r["controls"]["turns"] == r["controls"]["matching"] == 2991
                       for game in samples.values() for r in game)
        rss = {role:median(r["peak_rss_bytes"] for r in group) for role,group in samples.items()}
        wall = {role:median(r["replay_wall_s"] for r in group) for role,group in samples.items()}
        return {"platform":platform.platform(),"python":platform.python_version(),"camera":camera.name,
                "camera_index_sha256":sha256((camera/"pictures.json").read_bytes()).hexdigest(),
                "player_sha256":sha256((source/"agent.py").read_bytes()).hexdigest(),
                "scripts":{k:sha256(p.read_bytes()).hexdigest() for k,p in scripts.items()},
                "damaged_jpeg_rejected":damaged_camera(source,kit,camera,temp), "same_controls":controls,
                "samples":samples, "median_peak_rss_bytes":rss, "median_replay_wall_s":wall,
                "passed":controls and rss["bounded"] <= .60*rss["original"] and wall["bounded"] <= 1.10*wall["original"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","kit","camera"):
        cli.add_argument(key,type=lambda s:Path(s).resolve())
    cli.add_argument("--previous",type=Path)
    cli.add_argument("--worker",type=Path)
    args = cli.parse_args()
    result = (worker(args.worker,args.source,args.kit,args.camera) if args.worker else
              compare(args.source,args.kit,args.camera,args.previous))
    print(json.dumps(result,indent=2))
