"""Stage a pixel-only practice game with the same neutral brief for every presentation."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "one-new-light"))
from stage_game import GAMES, copy_organizer

GOAL = "Repeat the growing pattern of flashing pads in order."
CONTROLS = "Press any key to start. Click the colored pads in order."
SOURCES = {"added": GAMES["second"],
           "replayed": ("Ankita15k/SimonSays", "699ba293585365b9ce40900b5239531fb0b3d024",
                        "8024baf68cd37ffc33611f7a147ba5dee6833bb68ff01113066722d02067cf30"),
           "third": ("srividya-kuntla/Play-Simon-Says-Game", "5c9304da6c988377c77ec60c4fc5de1b02d58f5d",
                     "d646487062980bcacc9800216f41d3c8b7ade0232b068549a9fb1bbc3b5ed968")}
CASES = {"development": ("added", [840,720], "2027-02-13", "four-pads-february"),
         "replay-development": ("replayed", [840,720], "2026-12-24", "neutral-rule-first-replay"),
         "added-fresh": ("added", [800,700], "2027-03-09", "neutral-pattern-march"),
         "replay-fresh": ("replayed", [840,740], "2027-04-15", "neutral-pattern-april"),
         "third": ("third", [820,720], "2027-05-13", "neutral-pattern-may"),
         "only-new": ("only-new", [640,560], "2027-06-03", "matched-memory"),
         "show-all": ("show-all", [640,560], "2027-06-03", "matched-memory"),
         "ambiguous": ("ambiguous", [640,560], "2027-06-03", "matched-memory")}


def stage(case, sdk, output, archive=None):
    source,size,_,_ = CASES[case]
    copy_organizer(sdk, output)
    dest=output/"assets"
    if source in SOURCES:
        repo, revision, digest = SOURCES[source]
        if archive:
            data=archive.read_bytes()
        else:
            with urlopen(f"https://codeload.github.com/{repo}/tar.gz/{revision}", timeout=40) as response:
                data=response.read()
        if sha256(data).hexdigest()!=digest:
            raise ValueError("Upstream game archive differs from the registered pin.")
        with tarfile.open(fileobj=BytesIO(data)) as files:
            files.extractall(dest,filter="data")
        entry,=dest.glob("*/index.html")
    else:
        dest.mkdir()
        entry=dest/"index.html"
        shutil.copyfile(HERE/"paired-board.html",entry)
        (dest/"presentation.js").write_text("const presentation = "+json.dumps(source)+";\n")
    game={"title":"Memory game","genre":"Memory","published":False,"entry":entry.relative_to(dest).as_posix(),
          "controls":CONTROLS,"description":GOAL}
    (output/"games.json").write_text(json.dumps({"default_minutes":.5,"default_viewport":size,
                                                "games":{"memory":game}},indent=2)+"\n")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES);cli.add_argument("sdk",type=Path);cli.add_argument("output",type=Path)
    cli.add_argument("--archive",type=Path)
    args=cli.parse_args();stage(args.case,args.sdk,args.output,args.archive)
