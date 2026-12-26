"""Time a first warehouse decision in a fresh participant directory on the replay host."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import thread_time_ns


def first(source, kit, camera, prepare):
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent, UnfamiliarGame
    from gga.protocol import Observation

    player = Agent()
    start = thread_time_ns()
    if prepare:
        # Independent of the upcoming game and the actual participant instance.
        UnfamiliarGame().configure("", "")
    setup = thread_time_ns() - start
    packet = json.loads((camera/"pictures.json").read_bytes())[0]
    first_context = json.loads((camera/"camera-requests.jsonl").read_bytes().splitlines()[0])
    issued = json.loads((camera/"turns.jsonl").read_bytes().splitlines()[0])
    def image(key):
        contents = (camera/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(contents).hexdigest() == key
        return contents
    obs = Observation(image=image(packet["image"]),elapsed_s=packet["seconds"],frame=packet["frame"],
                      held=packet["held"],frames=[(t,image(k)) for t,k in packet["recent"]],
                      history=[(t,image(k)) for t,k in first_context["history"]],**first_context["fields"])
    start = thread_time_ns()
    reply = player.step(obs,first_context["tools"])
    elapsed = thread_time_ns() - start
    assert (reply.tool, reply.params) == (issued["tool"], issued["params"])
    return dict(setup_ms=setup/1e6,callback_ms=elapsed/1e6,opening=packet["image"],reply=[reply.tool,reply.params])


def measure(cameras, kit, previous, candidate):
    here = Path(__file__).resolve().parent
    pins = [json.loads(p.read_bytes()) for p in (here.parents[1]/"pictured-movement/release.json",here/"builds.json")]
    results = {}
    for case,package,pin in (("100-candidate",candidate,pins[1]),("79-previous",previous,pins[0])):
        assert sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest() == pin["notebook"]
        assert sha256((package/"practice-source.tar.gz").read_bytes()).hexdigest() == pin["source"]
        with tarfile.open(package/"practice-source.tar.gz") as archive:
            for file in (package/"installed").glob("*.py"):
                assert file.read_bytes() == archive.extractfile(file.name).read()
        records = {k:[] for k in ("fresh","prepare")}
        for i in range(9):
            for mode in (("fresh","prepare") if i%2==0 else ("prepare","fresh")):
                with TemporaryDirectory() as tmp:
                    source = Path(tmp)
                    for file in (package/"installed").iterdir():
                        if file.is_file() and file.suffix in (".py",".so"):
                            shutil.copyfile(file,source/file.name)
                    command = [sys.executable,__file__,"one",source,kit,cameras/case,mode]
                    records[mode].append(json.loads(subprocess.check_output(command)))
        summary = {k:{field:median(v[field] for v in trials) for field in ("setup_ms","callback_ms")}
                   for k,trials in records.items()}
        assert len({v["opening"] for trials in records.values() for v in trials}) == 1
        results[case] = dict(notebook=pin["notebook"],medians=summary,records=records)
    return dict(host=platform.system(),machine=platform.machine(),python=platform.python_version(),cases=results)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="job",required=True)
    one=sub.add_parser("one")
    for key in ("source","kit","camera"):
        one.add_argument(key,type=Path)
    one.add_argument("mode",choices=("fresh","prepare"))
    check=sub.add_parser("compare")
    for key in ("cameras","kit","previous","candidate","output"):
        check.add_argument(key,type=Path)
    a=p.parse_args()
    if a.job=="one":
        print(json.dumps(first(a.source,a.kit,a.camera,a.mode=="prepare")))
    else:
        result=measure(a.cameras,a.kit,a.previous,a.candidate)
        a.output.write_text(json.dumps(result,indent=2)+"\n")
        for case,row in result["cases"].items(): print(case,row["medians"])
