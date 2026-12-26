"""Build one offline camera trial from the pinned original game and organizer SDK."""
from argparse import ArgumentParser
from hashlib import sha1, sha256
import json
from pathlib import Path
import shutil
import subprocess

COURSES = {
    "dev": ("tadashi6x6/fantastic-potato", "9f51c0ddc71e4fb95023580a64fda4df9929d413",
            ("index.html", "LICENSE"), "Press Space to flap. Press R to restart after game over."),
    "transfer": ("uselessbruh-stack/ub-flappy", "3eb3af6c42997aad744aff25dc29c3be98fd4844",
                 ("index.html", "script.js", "style.css", "LICENSE"), "Press Space or Arrow Up to flap."),
}

def prepare(course, sdk, dest, width, height):
    repo, commit, files, controls = COURSES[course]
    listing = json.loads(subprocess.check_output(["gh","api",f"repos/{repo}/contents?ref={commit}"]))
    blobs = {entry["name"]:entry["sha"] for entry in listing}
    dest.mkdir(parents=True)
    for name in ("gga", "kaggle_evaluation"):
        shutil.copytree(sdk/name, dest/name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    site = dest/"assets"/"course"
    site.mkdir(parents=True)
    hashes = {}
    for name in files:
        raw = subprocess.check_output(["gh","api",f"repos/{repo}/contents/{name}?ref={commit}",
                                       "-H","Accept: application/vnd.github.raw+json"])
        if sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=blobs[name]:
            raise ValueError(f"Unexpected upstream bytes for {name}")
        (site/name).write_bytes(raw)
        hashes[name] = sha256(raw).hexdigest()
    game = {"title":"course","genre":"arcade","entry":"course/index.html","published":False,
            "description":"Fly through gaps between pipes to score points. Avoid hitting the pipes or ground.",
            "controls":controls}
    (dest/"games.json").write_text(json.dumps({"default_minutes":0.5,"default_viewport":[width,height],
                                               "games":{"course":game}},indent=2)+"\n")
    (dest/"source.json").write_text(json.dumps({"repository":repo,"commit":commit,"files":hashes},indent=2)+"\n")

if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("course",choices=COURSES)
    for key in ("sdk","dest"):
        parser.add_argument(key,type=Path)
    parser.add_argument("width",type=int)
    parser.add_argument("height",type=int)
    prepare(**vars(parser.parse_args()))
