"""Play the registered courses through the official notebook prediction endpoint."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
BENCH = STUDY.parents[1]
CASES = (
    ("april30", "2031-04-30", "painted-course-april30-v1", ("revised","parent")),
    ("may9", "2031-05-09", "painted-launch-may9-v1", ("revised","parent")),
    ("may21", "2031-05-21", "painted-launch-may21-v1", ("parent","revised")),
    ("april8", "2031-04-08", "painted-course-april8-v1", ("parent","revised")),
    ("april19", "2031-04-19", "painted-course-april19-v1", ("parent","revised")),
)


def load(path):
    return json.loads(path.read_bytes())


def trials(root, previous, candidate, cases=CASES, *, study=HERE, minutes=.5):
    packages = {"parent":previous, "revised":candidate}
    pins = {role:load(folder/"package.json")["notebook"]
            for role,folder in (("parent",study.parent),("revised",study))}
    for role,path in packages.items():
        if sha256((path/"sdcp-contest.ipynb").read_bytes()).hexdigest() != pins[role]:
            raise ValueError(f"Unexpected {role} notebook")
    for name,day,salt,order in cases:
        for role in order:
            dest = root/f"{name}-{role}"
            book = packages[role]/"sdcp-contest.ipynb"
            if not dest.exists():
                other = "parent" if role == "revised" else "revised"
                ref = root/f"{name}-{other}"/"pictures"
                cmd = [sys.executable, BENCH/"unfamiliar-paddle/play.py", previous/"installed",
                       root/f"kit-{name}",book,dest,"course","--day",day,"--seed-salt",salt,"--minutes",str(minutes)]
                if ref.is_dir():
                    cmd.extend(["--reuse-camera",ref])
                with (root/f"{name}-{role}.log").open("x") as log:
                    subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
            record = load(dest/"practice.json")
            if (record["notebook_sha256"],record["practice_date"],record["practice_seed_salt"]) != (pins[role],day,salt):
                raise ValueError(f"Mismatched receipt for {dest.name}")
            print(dest.name, record["steps"], flush=True)


if __name__ == "__main__":
    trials(*map(Path,sys.argv[1:]))
