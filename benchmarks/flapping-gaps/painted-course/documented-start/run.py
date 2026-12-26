"""Play the repaired and fresh documented-start cases on the original organizer."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from run_pairs import PLAYER


def run(root,selected,trial):
    packages={"selected":selected,"shared-start":trial}
    pins=json.loads((HERE.parent/"players.json").read_bytes())
    pins["shared-start"]=json.loads((HERE/"package.json").read_bytes())["notebook"]
    for role,path in packages.items():
        if sha256((path/"sdcp-contest.ipynb").read_bytes()).hexdigest()!=pins[role]:
            raise ValueError(f"Unexpected notebook for {role}")
    for case,day,salt,roles in (
        ("april8","2031-04-08","painted-course-april8-v1",("shared-start",)),
        ("april19","2031-04-19","painted-course-april19-v1",("shared-start",)),
        ("april30","2031-04-30","painted-course-april30-v1",("shared-start","selected")),
    ):
        for role in roles:
            dest=root/f"{case}-{role}"
            reference=root/f"{case}-selected" if role=="shared-start" else root/f"{case}-shared-start"
            if not dest.exists():
                args=[sys.executable,PLAYER,selected/"installed",root/f"kit-{case}",
                      packages[role]/"sdcp-contest.ipynb",dest,"course","--day",day,
                      "--minutes",".5","--seed-salt",salt]
                if (reference/"pictures.json").exists():
                    args.extend(["--reuse-camera",reference/"pictures"])
                with dest.with_suffix(".log").open("x") as out:
                    subprocess.run(args,check=True,stdout=out,stderr=subprocess.STDOUT)
            receipt=json.loads((dest/"practice.json").read_bytes())
            if (receipt["notebook_sha256"],receipt["practice_date"],receipt["practice_seed_salt"])!=(pins[role],day,salt):
                raise ValueError("Incompatible recorded course")
            print(case,role,receipt["steps"],flush=True)


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
