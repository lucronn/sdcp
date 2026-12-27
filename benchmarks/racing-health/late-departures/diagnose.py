"""Replay both archived cameras and expose only the first changed reply on each."""
from difflib import unified_diff
from functools import partial
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import zipfile

from build import BASE, BENCH, HERE

EARLIER = HERE.parent / "queued-refill"


def read(path):
    return json.loads(path.read_bytes())


def camera_pair():
    name = "ubuntu-pair-off_line.tar.gz"
    url = "https://github.com/lucronn/sdcp/releases/download/queued-racing-refill/" + name
    with urlopen(url, timeout=120) as response:
        blob = response.read()
    assert sha256(blob).hexdigest() == read(EARLIER/"full"/(name+".json"))["sha256"]
    memory = BytesIO()
    with tarfile.open(fileobj=BytesIO(blob), mode="r:gz") as tar, zipfile.ZipFile(memory,"w") as archive:
        for member in tar:
            if "/off_line/" in member.name and not member.isdir():
                data = (archive.read(member.linkname)
                        if member.islnk() and member.linkname in archive.NameToInfo
                        else tar.extractfile(member).read())
                archive.writestr(member.name, data)
    return zipfile.ZipFile(memory)


def load_policy(name, source):
    spec = importlib.util.spec_from_file_location(name, source/"agent.py")
    policy = importlib.util.module_from_spec(spec)
    sys.modules[name] = policy
    spec.loader.exec_module(policy)
    return policy


def compare(folder, original, revision, notebook):
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    from race_score import read_racing_line

    assert read(folder/"practice.json")["notebook_sha256"] == notebook
    replay = run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    serialize = partial(Client.serialize_request, None)
    old, new = original.Agent(), revision.Agent()
    conflict = revision.conflicting_stripe
    events = []

    def record(colors, car, obs, speed):
        rejected = conflict(colors, car, obs, speed)
        if rejected:
            events.append(dict(frame=obs.frame, car=list(car[:2]), speed=speed,
                               stripe=revision.scoring_stripe_center(colors.line),
                               program=obs.program))
        return rejected

    revision.conflicting_stripe = record
    first = None
    count = 0
    for turn, context, raw, tools, _ in replay["camera_turns"](folder, 2999, serialize):
        before = old.step(Observation(**raw), tools)
        expected = [turn["tool"], turn["params"]]
        assert [before.tool, before.params] == expected
        count += 1
        if first is not None:
            continue
        after = new.step(Observation(**raw), tools)
        if [after.tool, after.params] != expected:
            assert events[-1]["frame"] == turn["frame"] and after.tool == "skip"
            assert new.race_scroll.next_car is None and new.race_scroll.next_full_health is None
            first = dict(**events[-1], image=turn["image_sha256"], request=context["wire_sha256"],
                         recorded=expected, revised=[after.tool, after.params])
    assert count == 2999 and first is not None
    pictures = {round(t*20): key for p in read(folder/"pictures.json") for t,key in p["recent"]}
    views = []
    for tick in range(first["frame"] - 1, first["frame"] + 17):
        key = pictures[tick]
        jpeg = (folder/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        image = original.track_image(jpeg)
        views.append(dict(frame=tick, jpeg=key, stripe=read_racing_line(image)))
    assert views[1]["jpeg"] == first["image"] and views[1]["stripe"] == "green"
    return dict(notebook=notebook, original_replies=count, first=first, recorded_pictures=views)


def diagnose(selected, refill, trial, kit):
    sys.path[:0] = [str(selected), str(kit)]
    for directory, package in ((selected, BASE), (refill, EARLIER), (trial, HERE)):
        assert sha256((directory/"agent.py").read_bytes()).hexdigest() == read(package/"package.json")["agent"]
    # Apply the same changes at their surrounding lines in the earlier refill participant.
    changes = unified_diff((selected/"agent.py").read_text().splitlines(True),
                           (trial/"agent.py").read_text().splitlines(True),
                           "a/agent.py", "b/agent.py", n=1)
    with TemporaryDirectory() as tmp, camera_pair() as cameras:
        combined = Path(tmp)
        shutil.copyfile(refill/"agent.py", combined/"agent.py")
        for helper in refill.glob("*.so"):
            shutil.copyfile(helper, combined/helper.name)
        subprocess.run(["patch", "-s", "-F0", "-p1"], input="".join(changes), text=True,
                       cwd=combined, check=True, stdout=sys.stderr)
        report = {}
        for role, source, alternate, pins in (("selected", selected, trial, BASE),
                                               ("trial", refill, combined, EARLIER)):
            folder = zipfile.Path(cameras, at=role+"/off_line/")
            report[role] = compare(folder, load_policy(role, source), load_policy(role+"_new", alternate),
                                   read(pins/"package.json")["notebook"])
        return report


if __name__ == "__main__":
    print(json.dumps(diagnose(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
