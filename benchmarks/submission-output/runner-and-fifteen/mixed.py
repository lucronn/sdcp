"""Play the two anonymous games through a single ordinary organizer listener."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def prepare(runner, puzzle, dest):
    pins = json.loads((HERE/"fixture.json").read_bytes())
    sdk = json.loads((BENCH/"submission-output/public-roster/hosted-linux/inputs.json").read_bytes())["files"]
    dest.mkdir()
    games = {}
    for source, key in ((runner,"field-a"),(puzzle,"board")):
        settings = json.loads((source/"games.json").read_bytes())
        if set(settings["games"])!={key}:
            raise ValueError("Unexpected source registry")
        for name, expected in sdk.items():
            if not name.startswith(("gga/","kaggle_evaluation/")):
                continue
            raw=(source/name).read_bytes()
            if sha256(raw).hexdigest()!=expected:
                raise ValueError("Unexpected organizer code at "+name)
            target=dest/name
            if source==runner:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
        files={p.relative_to(source/"assets").as_posix():p for p in (source/"assets").rglob("*") if p.is_file()}
        if {n:sha256(p.read_bytes()).hexdigest() for n,p in files.items()}!=pins[key]:
            raise ValueError("The game differs from the previously measured fixture")
        for name,p in files.items():
            target=dest/"assets"/name
            if target.exists():
                raise ValueError("The two game fixtures overlap")
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,target)
        games[key]={**settings["games"][key],"viewport":settings["default_viewport"]}
        if games[key]["published"]:
            raise ValueError("Expected an anonymous practice game")
    (dest/"games.json").write_text(json.dumps({"default_viewport":[800,600],"default_minutes":1.5,"games":games},indent=2)+"\n")


def circuit(source, kit, book, output, reverse):
    sys.path.insert(0,str(BENCH/"mixed-practice-roster"))
    from play import play
    play(source,kit,book,output,games="board,field-a" if reverse else "field-a,board",
         anonymous={"field-a","board"}, minutes=1.5, day=date(2026,12,26),seed_salt=None,record_listener=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="mode",required=True)
    prep,play=sub.add_parser("prepare"),sub.add_parser("play")
    for name in ("runner","puzzle","dest"):
        prep.add_argument(name,type=lambda v:Path(v).resolve())
    for name in ("source","kit","book","output"):
        play.add_argument(name,type=lambda v:Path(v).resolve())
    play.add_argument("--reverse",action="store_true")
    args=vars(cli.parse_args())
    (prepare if args.pop("mode")=="prepare" else circuit)(**args)
