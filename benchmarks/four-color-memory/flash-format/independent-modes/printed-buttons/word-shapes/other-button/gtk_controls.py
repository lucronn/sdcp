"""Check original bounded GTK label pixels in isolation, after freezing both readers."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

from PIL import Image

# Visible button interiors, annotated on native pixels before running recognition.
SCREENS = [
    ("native-development-2/editor-save-dialog.png", 54, 1166),
    ("save-dialog-893179.png", 30, 1142),
    ("workspace-final-1/editor-save-dialog.png", 6, 1118),
    ("workspace-final-2/editor-save-dialog.png", 6, 1118),
]


def extract(evidence, crops):
    crops.mkdir()
    rows = []
    for name,cancel,save in SCREENS:
        path = evidence/name
        with Image.open(path) as image:
            assert image.size == (1280,800)
            for target,left,near in (("Cancel",cancel,"Cancei"),("Save",save,"Safe")):
                box = (left+7,64,left+72,86)
                crop = image.crop(box).convert("L")
                key = sha256(crop.tobytes()).hexdigest()
                crop.save(crops/(key+".png"))
                rows.append(dict(capture=name,screen_sha256=sha256(path.read_bytes()).hexdigest(),bounds=box,
                                 requested=target,near=near,pixels=key))
    (crops/"crops.json").write_text(json.dumps(rows,indent=2)+"\n")


def install(path, name):
    spec = spec_from_file_location(name,path/"button_print.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def score(crops, previous, revised, output):
    readers = {"released":install(previous,"original_button"),"revised":install(revised,"revised_button")}
    rows = json.loads((crops/"crops.json").read_bytes())
    for row in rows:
        with Image.open(crops/(row["pixels"]+".png")) as crop:
            assert sha256(crop.tobytes()).hexdigest() == row["pixels"]
            for role,reader in readers.items():
                text = reader.printed_label(crop)
                def supports(word):
                    if not text:
                        return False
                    return reader.label_match(text,word.casefold())[1] if hasattr(reader,"label_match") else text==word.casefold()
                row[role] = dict(optical_text=text,correct=supports(row["requested"]),wrong_neighbor=supports(row["near"]))
    distinct = {r["pixels"]:r for r in rows}
    summary = {role:dict(correct=sum(r[role]["correct"] for r in rows),
                         distinct_correct=sum(r[role]["correct"] for r in distinct.values()),
                         false_matches=sum(r[role]["wrong_neighbor"] for r in rows)) for role in readers}
    report = dict(boxes=len(rows),distinct=len(distinct),summary=summary,rows=rows)
    output.write_text(json.dumps(report,indent=2)+"\n")
    print(report["boxes"],report["distinct"],summary)


def system_ocr(crops, project, output):
    sys.path.insert(0,str(project))
    from deploy.vps.text_readback import LocalOCR, recognize
    worker = LocalOCR()
    rows = {}
    try:
        worker.prepare()
        if not worker.process or worker.process.poll() is not None:
            raise RuntimeError("The installed desktop OCR worker is unavailable")
        for path in sorted(crops.glob("*.png")):
            with Image.open(path) as image:
                assert sha256(image.tobytes()).hexdigest() == path.stem
                rgba = image.convert("RGBA")
                row = {}
                for enhanced in (False,True):
                    words = recognize(rgba.tobytes(),*rgba.size,worker=worker,run="desktop-label-check",
                                      label_contrast=enhanced)
                    row["label_contrast" if enhanced else "ordinary"] = [w.text for w in words]
                rows[path.stem] = row
    finally:
        worker.close()
    output.write_text(json.dumps(rows,indent=2)+"\n")
    print(rows)


if __name__=="__main__":
    fn = {"extract":extract, "score":score, "system":system_ocr}[sys.argv[1]]
    fn(*(Path(s).resolve() for s in sys.argv[2:]))
