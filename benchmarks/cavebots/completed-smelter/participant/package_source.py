"""Rebuild and test the participant from the full-price source distribution."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tarfile

HERE = Path(__file__).resolve().parent
CAVE = HERE.parents[1]


def update_builder(directory):
    builder = directory / "build_submission.py"
    text = builder.read_text()
    anchor = "            code_cell('flood-puzzle',"
    assert text.count(anchor) == 1
    definition = "            code_cell('smelter-heading', '%%writefile smelter_heading.py\\n' + Path(__file__).with_name('smelter_heading.py').read_text(encoding='utf-8')),\n"
    text = text.replace(anchor, definition + anchor)
    original = "json.dumps(build_notebook(source), indent=1)"
    utf8 = "json.dumps(build_notebook(source), ensure_ascii=False, indent=1)"
    if original in text:
        text = text.replace(original, utf8)
    assert text.count(utf8) == 1
    builder.write_text(text)


def stage(parent, candidate, directory):
    source_pin = json.loads((CAVE / "generator-line/source-package.json").read_bytes())
    participant = json.loads((HERE / "package.json").read_bytes())
    assert sha256(parent.read_bytes()).hexdigest() == source_pin["source"]
    assert source_pin["notebook"] == participant["parent"]
    directory.mkdir(parents=True,exist_ok=False)
    with tarfile.open(parent) as archive:
        archive.extractall(directory,filter="data")
    for key, filename in (("agent","agent.py"),("heading_module","smelter_heading.py")):
        produced = candidate / filename
        assert sha256(produced.read_bytes()).hexdigest() == participant[key]
        shutil.copyfile(produced,directory / filename)
    update_builder(directory)
    return source_pin, participant


def package(parent, candidate, kit, output):
    from runpy import run_path
    root = output / "staged"
    base, trial = stage(parent, candidate, root)
    lib = CAVE.parent / "racing-health/racing-side-clearance"
    sys.path.insert(0,str(lib))
    pack = run_path(str(lib / "release_package.py"))["pack_staged"]
    built = pack(root,kit,output,base,{**trial,"additional_native_helpers":["fifteen_walk_v1.so"]})
    assert built["installed_tests"] == 994
    assert (output / "sdcp-contest.ipynb").read_bytes() == (candidate / "sdcp-contest.ipynb").read_bytes()
    return built


if __name__ == "__main__":
    print(json.dumps(package(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
