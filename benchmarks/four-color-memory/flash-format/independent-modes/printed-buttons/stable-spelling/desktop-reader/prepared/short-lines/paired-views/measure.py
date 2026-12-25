"""Time the same complete button decision, including both native contrast readings."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from runpy import run_path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
BASE = run_path(str(HERE.parent / "measure.py"))
OPENING = HERE.parent / "ubuntu-opening.jpg"


def trace():
    import agent
    import menu_readback as menu
    import psutil

    jpeg = OPENING.read_bytes()
    assert sha256(jpeg).hexdigest() == BASE["OPENING_SHA"]
    start = perf_counter_ns()
    if hasattr(menu, "prepare_readers"):
        assert menu.prepare_readers()
        readers = [menu.worker(), menu.worker(True)]
    else:
        readers = [BASE["native_worker"]()]
    preparation = (perf_counter_ns() - start) / 1e6
    children = [psutil.Process(r.process.pid) for r in readers]
    events = []

    def record(original, channel):
        def wrapped(image, run):
            begin = perf_counter_ns()
            data = original(image, run)
            end = perf_counter_ns()
            events.append((channel, begin, end, image, data))
            return data
        return wrapped

    for index, reader in enumerate(readers):
        reader.tsv = record(reader.tsv, index)

    def cpu_ms():
        times = [child.cpu_times() for child in children]
        return 1000 * sum(t.user + t.system for t in times)

    before = cpu_ms()
    begin = perf_counter_ns()
    point = agent.pictured_mode_start(jpeg, "Amber Coast Mode")
    end = perf_counter_ns()
    cpu = cpu_ms() - before
    rss = sum(p.memory_info().rss for p in children)
    pss = sum(p.memory_full_info().pss for p in children) if sys.platform == "linux" else None
    threads = [p.num_threads() for p in children]

    calls = []
    from ocr_client import read_words
    for lane, start, finish, image, data in sorted(events, key=lambda e: e[1]):
        assert data is not None
        calls.append(dict(lane=lane, start_ms=(start-begin)/1e6, end_ms=(finish-begin)/1e6,
                          size=image.size, pixels=sha256(image.tobytes()).hexdigest(),
                          tsv=sha256(data).hexdigest(),
                          words=[[w.text,w.confidence] for w in read_words(data.decode("utf-8"))]))
    overlap = sum(max(0, min(a["end_ms"],b["end_ms"])-max(a["start_ms"],b["start_ms"]))
                  for i,a in enumerate(calls) for b in calls[i+1:] if a["lane"]!=b["lane"])
    for reader in readers:
        reader.close()
    return dict(point=point, calls=calls, workers=len(readers), native_threads=threads,
                decision_ms=(end-begin)/1e6, prepare_ms=preparation, overlap_ms=overlap,
                cpu_ms=cpu, child_rss_mib=rss/2**20, child_pss_mib=pss/2**20 if pss is not None else None)


def participant(command, package, kit, extra=None):
    source = BASE["source_for"](package)
    env = {**os.environ, **(extra or {}), "PYTHONPATH":os.pathsep.join((str(source),str(kit)))}
    result = subprocess.run([sys.executable, __file__, command], env=env, cwd=source,
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout.splitlines()[-1])


def compare(previous, trial, kit, output):
    packs = {"previous":previous, "trial":trial}
    books = {}
    helpers = json.loads((HERE/"package.json").read_bytes())["native_helpers"]
    for role, package in packs.items():
        raw = (package/"sdcp-contest.ipynb").read_bytes()
        pin = json.loads(((HERE if role=="trial" else HERE.parent)/"candidate.json").read_bytes())
        assert sha256(raw).hexdigest()==pin["notebook"]
        books[role]=BASE["cells"](json.loads(raw))
        src=BASE["source_for"](package)
        for cell in books[role].values():
            if cell.startswith("%%writefile "):
                head, _, body=cell.partition("\n")
                assert (src/head.split()[1]).read_text()==body
        if not (src/"jpeg_rows_v1.so").exists():
            subprocess.run([sys.executable,"-c", books[role]["native-helpers"]],cwd=src,check=True)
        assert all((src/h).is_file() for h in helpers)
    changed=[k for k in books["trial"] if books["trial"][k]!=books["previous"][k]]
    assert list(books["previous"])==list(books["trial"]) and changed==["menu-readback","server"]
    pairs = [{role:participant("trace", packs[role], kit) for role in
              (("previous","trial") if i%2==0 else ("trial","previous"))} for i in range(8)]

    def evidence(row):
        return sorted((c["size"],c["pixels"],c["tsv"]) for c in row["calls"])
    identical = all(p["trial"]["point"]==p["previous"]["point"]==[0.4328125,0.35096153846153844]
                    and len(evidence(p["trial"]))==4 and evidence(p["previous"])==evidence(p["trial"]) for p in pairs)
    keys = ["decision_ms","prepare_ms","cpu_ms","overlap_ms","child_rss_mib"]
    if sys.platform=="linux":
        keys.append("child_pss_mib")
    medians={role:{k:round(median(p[role][k] for p in pairs),3) for k in keys} for role in packs}
    with TemporaryDirectory() as empty:
        panels = {condition:{role:participant("panel",pack,kit,env) for role,pack in packs.items()}
                  for condition,env in (("available",{}),("absent",{"TESSDATA_PREFIX":empty}))}
    cases=json.loads((BASE["OPTICS"]/"fresh-panel.json").read_bytes())["cases"]
    agreements={}
    for condition, roles in panels.items():
        version = "trial" if condition=="available" else "previous"
        expected=[dict(camera=c["camera"],point=c[version]["point"]) for c in cases]
        agreements[condition]=roles["trial"]["rows"]==roles["previous"]["rows"]==expected and all(
            r["ready"]==(condition=="available") for r in roles.values())
    reduction=1-medians["trial"]["decision_ms"]/medians["previous"]["decision_ms"]
    result=dict(platform=platform.platform(), camera=BASE["OPENING_SHA"], changed_cells=changed, pairs=pairs,
                medians=medians, identical=identical, all_overlap=all(p["trial"]["overlap_ms"]>0 for p in pairs),
                reduction=reduction, panel_checks=agreements, panels=panels)
    output.write_text(json.dumps(result,indent=2)+"\n")
    print(medians, agreements, identical, flush=True)


if __name__=="__main__":
    if sys.argv[1]=="trace":
        print(json.dumps(trace()))
    elif sys.argv[1]=="panel":
        print(json.dumps(BASE["panel"]()))
    else:
        compare(*(Path(p).resolve() for p in sys.argv[1:]))
