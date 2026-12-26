"""Recompute Snake release qualification from the two public downloads."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json
import tarfile

import pyarrow.parquet as pq
from circuit import BENCH, HERE, PINS, SELECTED, read
from score import measure

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def expand(archive,destination):
    with tarfile.open(archive) as packed:
        packed.extractall(destination,filter="data")

def inventory(archive):
    with tarfile.open(archive) as packed:
        return {m.name:sha256(packed.extractfile(m).read()).hexdigest() for m in packed if m.isfile()}

def compare_sources(before,after):
    versions = [inventory(d / "practice-source.tar.gz") for d in (before,after)]
    a,b = versions
    files = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    assert files == ["agent.py","growing_trail.py","jpeg_rows.py","tests/test_trail_legend.py","tests/test_trail_routes.py","tests/test_trail_rows.py"]
    a,b = (read(d / "sdcp-contest.ipynb") for d in (before,after))
    aa,bb = a.pop("cells"),b.pop("cells")
    assert a == b and len(aa) == len(bb) == 27 and [x["id"] for x in aa] == [x["id"] for x in bb]
    changed = [x["id"] for x,y in zip(aa,bb,strict=True) if x!=y]
    assert changed == ["agent","growing-trail","jpeg-rows-module"]
    return dict(files=files,changed_cells=changed,source_cells=len(aa))

def save_receipt(after):
    book = read(after / "sdcp-contest.ipynb")
    for cell in book["cells"]:
        cell["source"] = "".join(cell["source"])
    wire = json.dumps(book,separators=(",",":"),ensure_ascii=False).encode()
    pkg = read(HERE.parent / "package.json")
    saved,client = read(HERE / "hosted.json"),read(HERE / "serialization.json")
    assert saved["status"] == "COMPLETE" and saved["is_private"] and not any(saved[k] for k in ("enable_internet","enable_tpu","enable_gpu"))
    assert saved["competition_sources"] == ["generalist-gaming-agent"] and saved["release_notebook"] == client["released_sha256"] == pkg["notebook"]
    assert saved["compiled_helpers_in_output"] == pkg["native_helpers"] and len(pkg["native_helpers"]) == 6
    assert len(wire) == saved["returned_bytes"] and sha256(wire).hexdigest() == saved["returned_sha256"]
    assert saved["source_cells"] == client["cells"] == len(book["cells"])
    parquet = after / "offline-save.parquet"
    assert saved["output"]["sha256"] == digest(parquet) and pq.read_table(parquet).to_pylist() == saved["output"]["rows"] == [{"game_id":"placeholder","score":0.0}]
    assert pkg["installed_tests"] == 906 and "Ran 906 tests" in (HERE.parent / "installed-tests.txt").read_text()
    return dict(version=saved["version"],cells=saved["source_cells"],helpers=len(pkg["native_helpers"]),installed_tests=pkg["installed_tests"])

def verify(previous,candidate,asset=None):
    for role,folder in (("selected",previous),("candidate",candidate)):
        pin = read(PINS[role])
        assert digest(folder / "sdcp-contest.ipynb") == pin["notebook"] and digest(folder / "practice-source.tar.gz") == pin["source"]
    for k in ("mac-stock.tar.gz","ubuntu-stock.tar.gz","ubuntu-boundaries.tar.gz"):
        assert digest(previous / k) == read(SELECTED / "archives.json")[k]["sha256"]
    for name,info in read(HERE / "archives.json").items():
        assert (candidate / name).stat().st_size == info["bytes"] and digest(candidate / name) == info["sha256"]
    sources,offline = compare_sources(previous,candidate),save_receipt(candidate)
    core = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/qualification.py"))
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for role,folder in (("selected",previous),("candidate",candidate)):
            expand(folder / "ubuntu-boundaries.tar.gz", root / role)
        assert read(root / "candidate/stage.json")["source"] == read(PINS["candidate"])["source"]
        audit = run_path(str(BENCH / "worded-game-starts/direction-bindings/sentences/compatibility.py"))["audit"]
        hist = audit(root / "selected",root / "candidate",previous_release=SELECTED,new_release=HERE)
        history = {k:{"episodes":len(row["episodes"]), "same":row["same"], "different":row["different"]} for k,row in hist["paired"].items()}
        stock = {}
        for host in ("mac","ubuntu"):
            sides = []
            for role,folder in (("selected",previous),("candidate",candidate)):
                dest = root / (host + "-" + role)
                expand(folder / (host+"-stock.tar.gz"),dest)
                sides.append(core["read_circuit"](dest / "current",read(PINS[role])["notebook"]))
            games = core["compare_circuits"](*sides)
            data = read(HERE / (host + "-stock.json"))
            assert games == data["games"] and data["kit_files"] == len(read(BENCH/"submission-output/public-roster/hosted-linux/inputs.json")["files"])
            saves = core["verify_saves"](dest/"saves",read(PINS["candidate"]), candidate / "sdcp-contest.ipynb", read(HERE.parent/"package.json")["native_helpers"]) if host=="ubuntu" else []
            assert data["save_layouts"] == saves
            stock[host] = dict(matched_pictures=sum(x["matching_pictures"] for x in games.values()), matched_controls=sum(x["matching_controls"] for x in games.values()), clean=all(x["qualifies"] for x in games.values()), saves=saves)
        expand(candidate / "snake-control-circuit.tar.gz",root/"live")
        game = measure(root/"live",asset)
        assert json.loads(json.dumps(game)) == read(HERE / "control-games.json")
        assert read(HERE / "film.json")["sha256"] == digest(candidate/"keys-between-games.mp4")
    passed = game["passed"] and all(r == {"episodes":32,"same":6418,"different":0} for r in history.values()) and all(s["clean"] and s["matched_pictures"]==s["matched_controls"]==596 for s in stock.values())
    return dict(release=read(PINS["candidate"])["release"],notebook=read(PINS["candidate"])["notebook"],source=sources,offline=offline,history=history,stock=stock,live=game["passed"],qualified=passed)

if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("previous",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--asset",type=Path)
    p.add_argument("--write",type=Path)
    args = p.parse_args()
    report = verify(args.previous,args.candidate,args.asset)
    if args.write:
        args.write.write_text(json.dumps(report,indent=2)+"\n")
    else:
        assert report == read(HERE / "qualification.json")
        from installed import verify_install
        verify_install(HERE / "installed-entry.tar.gz",args.candidate / "snake-control-circuit.tar.gz",read(HERE / "installed-entry.json"))
    print(report)
