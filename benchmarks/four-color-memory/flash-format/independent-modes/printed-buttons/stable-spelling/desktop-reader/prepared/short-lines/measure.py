"""Time newly prepared English workers on the original Ubuntu menu picture."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OPTICS = HERE.parents[1]
OPENING_SHA = "652ca353b10a61b44658b1577310c91a32dc76277d5fbd0832e52c397baf29d9"


def native_worker():
    from menu_readback import worker
    reader = worker()
    reader.prepare()
    if reader.process is None or reader.process.poll() is not None:
        raise RuntimeError("A prepared English engine is required for this timing comparison")
    return reader


def reading():
    import agent
    import psutil
    from ocr_client import read_words

    jpeg = (HERE / "ubuntu-opening.jpg").read_bytes()
    assert sha256(jpeg).hexdigest() == OPENING_SHA
    reader = native_worker()
    process = psutil.Process(reader.process.pid)
    raw_calls = []
    native_call = reader.tsv

    def measured(image, run):
        start = perf_counter_ns()
        result = native_call(image, run)
        raw_calls.append((image.size, perf_counter_ns() - start, result))
        return result

    reader.tsv = measured
    before = process.cpu_times()
    start = perf_counter_ns()
    point = agent.pictured_mode_start(jpeg, "Amber Coast Mode")
    wall_ms = (perf_counter_ns() - start) / 1e6
    after = process.cpu_times()
    thread_count = process.num_threads()
    is_linux = sys.platform.startswith("linux")
    child_limit = process.environ().get("OMP_THREAD_LIMIT") if is_linux else None
    names = sorted({Path(m.path).name for m in process.memory_maps() if "libtesseract" in m.path}) if is_linux else []
    reader.close()
    calls = []
    for size, elapsed, data in raw_calls:
        if data is None:
            raise RuntimeError("Worker returned no TSV")
        words = read_words(data.decode("utf-8"))
        calls.append(dict(size=size, ms=round(elapsed/1e6, 3), tsv=sha256(data).hexdigest(),
                          words=[[w.text,w.confidence] for w in words]))
    return dict(point=point, decision_ms=round(wall_ms,3), calls=calls,
                worker_ms=round(sum(ns for _,ns,_ in raw_calls)/1e6,3),
                worker_cpu_ms=round(1000*(after.user+after.system-before.user-before.system),3),
                worker_threads=thread_count, parent_limit=os.getenv("OMP_THREAD_LIMIT"), child_limit=child_limit,
                libraries=names)


def panel():
    from agent import pictured_mode_start
    from menu_readback import worker
    reader = worker()
    reader.prepare()
    ready = reader.process is not None and reader.process.poll() is None
    cases = json.loads((OPTICS / "fresh-panel.json").read_bytes())["cases"]
    rows = []
    with ZipFile(OPTICS / "fresh-pictures.zip") as archive:
        for case in cases:
            data = archive.read(case["camera"] + ".jpg")
            assert sha256(data).hexdigest() == case["camera"]
            point = pictured_mode_start(data, case["requested"])
            rows.append(dict(camera=case["camera"],point=point))
    reader.close()
    return dict(ready=ready, rows=rows)


def source_for(package):
    return package / ("installed" if (package/"installed").is_dir() else "source")


def participant(mode, package, kit, extra=None):
    source = source_for(package)
    env = {**os.environ, **(extra or {}), "PYTHONPATH":os.pathsep.join((str(source), str(kit)))}
    completed = subprocess.run([sys.executable, __file__, mode], cwd=source,
                               env=env, check=True, capture_output=True, text=True)
    return json.loads(completed.stdout.splitlines()[-1])


def cells(book):
    return {c["id"]:"".join(c["source"]) for c in book["cells"]}


def compare(previous, trial, kit, output):
    packages = {"previous":previous, "trial":trial}
    books = {}
    for role, package in packages.items():
        raw = (package/"sdcp-contest.ipynb").read_bytes()
        expected = (HERE if role=="trial" else HERE.parent)/"candidate.json"
        assert sha256(raw).hexdigest() == json.loads(expected.read_bytes())["notebook"]
        books[role] = cells(json.loads(raw))
        for cell in books[role].values():
            if cell.startswith("%%writefile "):
                header, _, body = cell.partition("\n")
                assert (source_for(package) / header.split()[1]).read_text() == body
    assert books["previous"].keys() == books["trial"].keys()
    changed = [k for k in books["trial"] if books["previous"][k]!=books["trial"][k]]
    assert changed == ["ocr-client"]
    baseline = source_for(previous)
    if not (baseline/"jpeg_rows_v1.so").exists():
        subprocess.run([sys.executable,"-c", books["previous"]["native-helpers"]],cwd=baseline,check=True)
    expected_helpers = json.loads((HERE/"package.json").read_bytes())["native_helpers"]
    assert all((source_for(p)/helper).is_file() for p in packages.values() for helper in expected_helpers)

    pairs = []
    for i in range(8):
        order = ("previous","trial") if i%2==0 else ("trial","previous")
        pair = {role:participant("trace", packages[role], kit) for role in order}
        pairs.append(pair)
    def calls(row):
        return [(c["size"],c["tsv"],c["words"]) for c in row["calls"]]
    identical = all(pair["trial"]["point"]==pair["previous"]["point"]==[0.4328125,0.35096153846153844]
                    and len(pair["trial"]["calls"])==4 and calls(pair["trial"])==calls(pair["previous"]) for pair in pairs)
    summary = {role:{key:median(p[role][key] for p in pairs) for key in
                     ("decision_ms","worker_ms","worker_cpu_ms","worker_threads")} for role in packages}
    improvement = 1 - summary["trial"]["decision_ms"] / summary["previous"]["decision_ms"]
    with TemporaryDirectory() as empty:
        panels = {condition:{role:participant("panel", p, kit, environment) for role,p in packages.items()}
                  for condition,environment in (("available",{}),("absent",{"TESSDATA_PREFIX":empty}))}
    cases = json.loads((OPTICS/"fresh-panel.json").read_bytes())["cases"]
    expected = {condition:[dict(camera=row["camera"],point=row[version]["point"]) for row in cases]
                for condition,version in (("available","trial"),("absent","previous"))}
    agreements = {}
    for condition, roles in panels.items():
        agreements[condition] = dict(same_results=roles["previous"]["rows"]==roles["trial"]["rows"],
                                     matches_archive=roles["trial"]["rows"]==expected[condition],
                                     engine_status=all(r["ready"]==(condition=="available") for r in roles.values()))
    limits = (all(r["trial"]["child_limit"]=="1" and r["trial"]["parent_limit"]==r["previous"]["parent_limit"]
                  and r["previous"]["child_limit"]==r["previous"]["parent_limit"] for r in pairs)
              if sys.platform.startswith("linux") else None)
    result = dict(platform=platform.platform(), available_cpus=len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else os.cpu_count(),
                  camera=OPENING_SHA, changed_cells=changed, eight_pairs=pairs, medians=summary,
                  identical_opening_reads=identical, decision_reduction=improvement, isolated_worker_limit=limits,
                  panels=panels, panel_comparison=agreements)
    output.write_text(json.dumps(result,indent=2)+"\n")
    print(summary, agreements, identical, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "trace":
        print(json.dumps(reading()))
    elif sys.argv[1] == "panel":
        print(json.dumps(panel()))
    else:
        compare(*(Path(arg).resolve() for arg in sys.argv[1:]))
