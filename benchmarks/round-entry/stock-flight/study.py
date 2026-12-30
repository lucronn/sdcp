"""Freeze both notebooks and playable sample inputs; run the registered ten-minute comparisons."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory, NamedTemporaryFile
from zlib import crc32


HERE = Path(__file__).resolve().parent
PARENT = "647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f"
PRACTICE = "a39aa5b0f2f74e8aa6b4feecafa4273239d7ceaad12ebfe1a7e5e1a2ec10e2ce"
CAPTURE = "ec5ec9a0596459711b7b5c00f4f0ff25fdd7a71bf11464d0567e3470a4cd24de"
ROLES = ("stock-r35", "stock-r36", "fresh-r36", "fresh-r35")
GAME = "asteroid_capitalist"


def pin(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def save(path, document):
    raw = (json.dumps(document, indent=2, allow_nan=False)+"\n").encode()
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=path.parent) as handle:
        handle.write(raw)
        handle.flush()
        try:
            os.link(handle.name,path)
        except FileExistsError:
            pass
    check(path.read_bytes()==raw,"Existing measurement differs")
    return pin(path)


def freeze(args):
    package = args.benchmarks/"round-entry/one-key/freeze.json"
    check(pin(package)==PRACTICE,"Wrong practice release")
    expected = json.loads(package.read_bytes())
    check(pin(args.source/"practice_notebook.py")==expected["practice"],"Wrong practice recorder")
    for file, sha in expected["sdk"].items():
        check(pin(args.kit/file)==sha,"Changed SDK file "+file)
    capture = args.benchmarks/"flight-closing/stock-clock/capture.py"
    check(pin(capture)==CAPTURE,"Changed public camera recorder")
    notebooks = {}
    for role, book in (("r35",args.parent),("r36",args.trial)):
        manifest = json.loads((book.parent/"build.json").read_bytes())
        check(manifest["notebook"]==pin(book),"Notebook differs from builder")
        notebooks[role] = {"notebook":manifest["notebook"], "agent":manifest["files"]["agent.py"]}
    check(notebooks["r35"]["notebook"]==PARENT and notebooks["r36"]["notebook"]!=PARENT,"Wrong parent or trial")
    q = json.loads(args.qualification.read_bytes())
    check(q["notebook"]==notebooks["r36"]["notebook"] and q["agent"]==notebooks["r36"]["agent"],"Wrong qualification")
    check(q["normal_rebuild"]==q["notebook"] and q["checks"]=={"tests":1112,"regressions":230,"restart":13},
          "Missing ordinary notebook qualification")
    return dict(game=GAME, minutes=10, fps=20, frames_per_decision=4, expected_requests=2999,
                expected_following_receipts=2998, notebooks=notebooks, qualification=pin(args.qualification),
                prior_practice=PRACTICE, capture=CAPTURE, study=pin(HERE/"study.py"),
                stock=dict(seed=708411611, salt="gga-v1", date="organizer default", order=["r35","r36"]),
                fresh=dict(salt_prefix="sdcp-patrol-", date="2026-12-30", order=["r36","r35"],
                           nonce="Decimal ID of public freeze comment on issue 399",
                           seed="unsigned CRC32 of salt, colon, game ID"),
                primary="Higher best confirmed cash in at least one course and no lower best on the other.",
                secondary=["total cash across restarts","confirmed reserve losses","first directional divergence",
                           "matched camera and pointer at divergence","diversions actually exercised"],
                attempts="Keep all completed attempts. Repeat only invalid technical captures, retaining the original.")


def register(lock, nonce, freeze_pin):
    check(type(nonce) is int and nonce>0,"Expected a public comment ID")
    salt = lock["fresh"]["salt_prefix"]+str(nonce)
    seed = crc32(f"{salt}:{GAME}".encode()) & 0xffffffff
    check(seed != lock["stock"]["seed"], "Coincident stock seed")
    return dict(freeze=freeze_pin, public_comment=nonce, roles=list(ROLES), stock_seed=lock["stock"]["seed"],
                fresh_date=lock["fresh"]["date"], fresh_salt=salt, fresh_seed=seed)


def main(args):
    lock = freeze(args)
    path = args.plan/"freeze.json"
    if args.mode=="freeze":
        print(save(path,lock),"freeze.json")
        return
    check(pin(path)==args.freeze_sha and json.loads(path.read_bytes())==lock,"Wrong study freeze")
    reg = register(lock,args.comment,args.freeze_sha)
    target = args.plan/"registration.json"
    if args.mode=="register":
        print(save(target,reg),"registration.json",reg["fresh_seed"])
        return
    check(pin(target)==args.registration_sha and json.loads(target.read_bytes())==reg,"Wrong course registration")
    course, role = args.arm.split("-")
    book = args.parent if role=="r35" else args.trial
    with TemporaryDirectory() as folder:
        stage = Path(folder)
        for name,source in (("kit",args.kit),("source",args.source),("sdcp-contest.ipynb",book)):
            (stage/name).symlink_to(source)
        command = [sys.executable,"-I","-B",str(args.benchmarks/"flight-closing/stock-clock/capture.py"),
                   str(stage),str(args.output),"--minutes","10","--game",GAME]
        if course=="fresh":
            command.extend(["--seed-salt",reg["fresh_salt"],"--practice-date",reg["fresh_date"]])
        if args.reference_pictures is not None:
            command.extend(["--reference-pictures",str(args.reference_pictures)])
        env = {**os.environ, "PATH":str(Path(sys.executable).parent)+os.pathsep+os.environ["PATH"],
               "VECLIB_MAXIMUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","GGA_HEADLESS":"1",
               "GGA_SEED_SALT":lock["stock"]["salt"]}
        run(command,env=env,check=True)
    receipt = json.loads((args.output/"practice.json").read_bytes())
    check(receipt["seed"]==reg[course+"_seed"] and receipt["notebook_sha256"]==lock["notebooks"][role]["notebook"],
          "Different delivered game seed or notebook")
    print(args.arm,receipt["seed"],receipt["steps"])


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode",required=True)
    for mode in ("freeze","register","capture"):
        sub = modes.add_parser(mode)
        for n in ("benchmarks","source","kit","parent","trial","qualification","plan"):
            sub.add_argument(n,type=lambda v:Path(v).resolve())
        if mode!="freeze":
            sub.add_argument("freeze_sha")
            sub.add_argument("comment",type=int)
        if mode=="capture":
            sub.add_argument("registration_sha")
            sub.add_argument("arm",choices=ROLES)
            sub.add_argument("output",type=lambda v:Path(v).resolve())
            sub.add_argument("--reference-pictures",type=lambda v:Path(v).resolve())
    args = parser.parse_args()
    if not (sys.flags.isolated and sys.dont_write_bytecode and __debug__):
        parser.error("Use python -I -B with assertions")
    main(args)
