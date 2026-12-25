"""Stage a private audit of the actual modules produced by a separate, unmodified save."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
PROBE = '''import base64, ctypes.util, hashlib, io, json, sys, time, zipfile
from pathlib import Path
matches = [p.parent for p in Path("/kaggle/input").rglob("ocr_client.py")
           if (p.parent / "agent.py").is_file()]
assert len(matches) == 1
root = matches[0]
for filename, expected in files.items():
    assert hashlib.sha256((root/filename).read_bytes()).hexdigest() == expected, filename
sys.path.insert(0,str(root))
for mount in (Path("/kaggle/input/competitions"), Path("/kaggle/input")):
    kit = mount / "generalist-gaming-agent"
    if (kit/"kaggle_evaluation/gga/gga_inference_server.py").is_file():
        sys.path.insert(1,str(kit))
        break
from agent import pictured_mode_start
from ocr_client import LocalOCR
reader = LocalOCR()
try:
    reader.prepare()
    ready = reader.process is not None and reader.process.poll() is None
finally:
    reader.close()
rows = []
with zipfile.ZipFile(io.BytesIO(base64.b64decode(pictures))) as data:
    for camera, requested in requests:
        jpg = data.read(camera+'.jpg')
        assert hashlib.sha256(jpg).hexdigest() == camera
        start = time.perf_counter()
        point = pictured_mode_start(jpg, requested)
        rows.append(dict(camera=camera, point=point, ms=round((time.perf_counter()-start)*1000,3)))
report = dict(notebook=notebook, local_library=ctypes.util.find_library("tesseract"), english_ready=ready, rows=rows)
Path("desktop-ocr-check.json").write_text(json.dumps(report,indent=2)+"\\n")
'''


def stage(bundle, pictures, output):
    config = json.loads((bundle / "kernel-metadata.json").read_bytes())
    assert config["is_private"] and not config["enable_internet"] and not config["enable_gpu"]
    file = config["code_file"]
    original = (bundle / file).read_bytes()
    candidate = json.loads((HERE / "candidate.json").read_bytes())
    assert sha256(original).hexdigest() == candidate["notebook"]
    original_book = json.loads(original)
    with ZipFile(pictures) as archive:
        cases = json.load(archive.open("cases.json"))
    from io import BytesIO
    images = BytesIO()
    with ZipFile(pictures) as source, ZipFile(images,"w",compression=ZIP_DEFLATED) as stripped:
        for row in cases:
            name = row["camera"] + ".jpg"
            stripped.writestr(name, source.read(name))
    inputs = [(row["camera"],row["requested"]) for row in cases]
    files = {}
    for c in original_book["cells"]:
        source = "".join(c["source"])
        if source.startswith("%%writefile "):
            first, code = source.split("\n",1)
            files[first.removeprefix("%%writefile ")] = sha256(code.encode()).hexdigest()
    header = f'notebook={candidate["notebook"]!r}\nfiles={files!r}\nrequests={inputs!r}\n'
    data = 'pictures=' + repr(base64.b64encode(images.getvalue()).decode()) + '\n'
    cell = dict(id="desktop-print-audit",cell_type="code",execution_count=None,outputs=[],metadata={},
                source=(header+data+PROBE).splitlines(keepends=True))
    book = {**original_book, "cells":[cell]}
    suffix = candidate["notebook"][:12]
    config["kernel_sources"] = [config["id"]]
    config["id"] = config["id"].split("/")[0] + "/sdcp-print-audit-" + suffix
    config["title"] = "SDCP Print Audit " + suffix
    output.mkdir()
    (output / file).write_text(json.dumps(book) + "\n")
    (output / "kernel-metadata.json").write_text(json.dumps(config, indent=2)+"\n")


if __name__ == "__main__":
    stage(*(Path(arg).resolve() for arg in sys.argv[1:]))
