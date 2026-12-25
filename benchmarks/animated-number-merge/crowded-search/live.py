"""Restore a registered original-game save and play through the organizer's camera."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

from PIL import Image
from panel import archived, HERE, SELECTED

BENCH = HERE.parents[1]
HOST = BENCH / "submission-output/public-roster/hosted-linux"
DAY = "2030-01-07"
COURSES = {"a":"mac-old-b-48", "b":"vps-old-a-16"}


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def install_game(kit, start):
    linux = run_path(str(HERE.parent / "linux-release/play_linux.py"))
    fixture, pins = linux["FIXTURE"], linux["IDS"]
    assert all(sha256((kit/name).read_bytes()).hexdigest() == pin for name,pin in pins["sdk_files"].items())
    original = linux["download"]("https://codeload.github.com/gabrielecirulli/2048/legacy.tar.gz/" + fixture["revision"],
                                 pins["game_archive"])
    with tarfile.open(fileobj=BytesIO(original)) as tar:
        entries = {m.name.partition("/")[2]:m for m in tar if m.isfile()}
        for name, pin in fixture["game_files"].items():
            raw = tar.extractfile(entries[name]).read()
            assert sha256(raw).hexdigest() == pin
            target = kit / "assets/field" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
    write(kit / "games.json", fixture["registry"])
    cells = [[None] * 4 for _ in range(4)]
    for i, value in enumerate(start["board"]):
        if value:
            x, y = i % 4, i // 4
            cells[x][y] = dict(value=value, position=dict(x=x, y=y))
    save = dict(grid=dict(size=4,cells=cells), score=start["score"], over=False, won=False, keepPlaying=False)
    page = kit / "assets/field/index.html"
    html = page.read_text()
    marker = '<script src="js/application.js"></script>'
    assert html.count(marker) == 1
    # This fixture writes the standard save before the unchanged game opens.
    initial = ('<script>{const s=new LocalStorageManager();s.setGameState(' + json.dumps(save)
               + ');s.setBestScore(' + str(start["score"]) + ');}</script>\n  ')
    page.write_text(html.replace(marker, initial + marker))


def measure(game, output, start, pin):
    sys.path.insert(0, str(HERE.parent / "early-turns/full-board"))
    from banner import label, models
    import score
    from check import read_pictures, confirmed
    rows = read_pictures(game, game / "notebook")
    practice = read(game / "practice.json")
    assert practice["notebook_sha256"] == pin["notebook"] and practice["practice_date"] == DAY
    pictures = read(game / "pictures.json")
    assert practice["steps"] == len(rows) == len(pictures)
    # A returned decision can precede the completed opening paint on some machines.
    first_board = next(r for r in rows if r["board"] is not None)
    assert first_board["board"] == start["board"]
    letters, digits = models(), score.templates()
    known = {}
    timeline = []
    samples = set(range(0, len(rows), 10)) | {len(rows)-1}
    for i,row in enumerate(rows):
        key = row["image_sha256"]
        if key not in known:
            raw = (game / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            with Image.open(BytesIO(raw)) as im:
                assert im.size == (840,850)
                end = label(im.convert("RGB"),letters)
                pair = score.panel_readings(im.crop((0,86,840,145)).convert("RGB"),digits)
            known[key] = (end, pair)
        end, pair = known[key]
        timeline.append(dict(frame=row["frame"], seconds=row["seconds"], picture=key, banner=end, panels=pair,
                             board=row["board"], key=row["key"]))
        if i in samples:
            shutil.copyfile(game/"pictures"/(key+".jpg"),output/"frames"/(str(row["frame"])+".jpg"))
    for name,row in (("first",rows[0]),("last",rows[-1])):
        shutil.copyfile(game/"pictures"/(row["image_sha256"]+".jpg"),output/(name+".jpg"))
    # Require both separate score boxes to agree in the last picture.
    pair = timeline[-1]["panels"]
    final = pair[0] if len(pair)==2 and pair[0] is not None and pair[0]==pair[1] else None
    terminal = next((a for a,b in zip(timeline,timeline[1:]) if a["banner"] in ("win","loss")
                     and b["banner"]==a["banner"] and b["frame"]==a["frame"]+4), None)
    result = dict(start=start, seed=practice["seed"], notebook=pin["notebook"], opening=rows[0]["image_sha256"],
                  first_readable_frame=first_board["frame"], seconds=practice["game_s"], score=final,
                  terminal=terminal, turns=len(rows), missing=sorted(set(range(4,1800,4))-{r["frame"] for r in rows}),
                  arrows=sum(bool(r["key"]) for r in rows),
                  confirmed_arrows=sum(bool(a["key"]) and confirmed(b["previous"],"press_key",b["frame"])
                                       for a,b in zip(rows,rows[1:]) if a["frame"]+4==b["frame"]),
                  errors={key:practice[key] for key in ("agent_errors","refused","dropped")},
                  organizer_row=practice["gateway_row"])
    write(output/"result.json", result)
    write(output/"timeline.json", timeline)
    for name in ("practice.json","turns.jsonl","pictures.json","gga_run_details.json","submission.parquet"):
        shutil.copyfile(game/name, output/name)


def run(root, role, course):
    out = root/"evidence"
    (out/"frames").mkdir(parents=True)
    package = root/"player"
    pin = read((SELECTED if role=="previous" else HERE)/"release.json")
    run_path(str(HOST/"prepare.py"))["stage"](package, notebook_release=pin)
    start = next(s for s in archived() if s["name"]==COURSES[course])
    kit = package / "kit"
    install_game(kit,start)
    with (out/"game.log").open("w") as log:
        subprocess.run([sys.executable, BENCH/"unfamiliar-paddle/play.py", package/"source", kit,
                        package/"sdcp-contest.ipynb", root/"game", "grid-a", "--minutes","1.5","--day",DAY,
                        "--seed-salt","crowded-number-"+course], stdout=log, stderr=subprocess.STDOUT, check=True)
    with tarfile.open(out/"original-game.tar.gz","w:gz",compresslevel=1) as bundle:
        for name in ("pictures","pictures.json","turns.jsonl","camera-requests.jsonl","practice.json",
                     "gga_run_details.json","submission.parquet"):
            p = root/"game"/name
            if p.exists():
                bundle.add(p,arcname=name)
    sys.path.insert(0, str(kit))
    measure(root/"game",out,start,pin)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("role",choices=("previous","trial"))
    p.add_argument("course",choices=COURSES)
    args=p.parse_args()
    run(args.root.resolve(),args.role,args.course)
