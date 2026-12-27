"""Keep the camera frames, action ledger and end-of-game evidence from one organizer run."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

LEDGERS = ("practice.json","pictures.json","turns.jsonl","submission.parquet")


def pack(game, role, destination):
    rows=json.loads((game/"pictures.json").read_bytes())
    images={digest for row in rows for _,digest in row.get("recent",())}
    files={game/name for name in LEDGERS}
    files.update(game/"pictures"/(digest+".jpg") for digest in images)
    files.update(p for p in game.iterdir() if p.is_file() and p.name.startswith(("cave-battle-","cave-dig-","cave_build_")))
    with destination.open("xb") as out, subprocess.Popen(["zstd","-q","-8","--long=26","-c"],
            stdin=subprocess.PIPE,stdout=out) as z:
        with tarfile.open(fileobj=z.stdin,mode="w|") as tar:
            for path in sorted(files):
                if path.parent.name=="pictures":
                    assert sha256(path.read_bytes()).hexdigest()==path.stem
                entry=tarfile.TarInfo((Path(role)/path.relative_to(game)).as_posix())
                entry.size=path.stat().st_size
                with path.open("rb") as stream:tar.addfile(entry,stream)
        z.stdin.close()
        if z.wait():raise RuntimeError("Could not pack original pictures")
    return {"file":destination.name,"members":len(files),"original_cameras":len(images),
            "bytes":destination.stat().st_size,"sha256":sha256(destination.read_bytes()).hexdigest()}


if __name__=="__main__":
    game,role,destination=sys.argv[1:]
    if role not in ("parent","trial"):raise ValueError("Use the played notebook role")
    print(json.dumps(pack(Path(game),role,Path(destination)),indent=2))
