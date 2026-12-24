"""Play each pinned notebook in a single participant process and retain its full mixed roster."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from evidence import archive
from stage_roster import HERE, BENCH, HOST, read, stage


def session(root, hosted, kit, selected, trial, current, *, share_cameras=False):
    root.mkdir(parents=True)
    records = root/"records"
    records.mkdir()
    releases = read(HERE/"releases.json")
    if hosted:
        install = run_path(str(HOST/"prepare.py"))["stage"]
        packages = {}
        for role,pins in releases.items():
            package = root/("package-"+role)
            install(package,notebook_release=pins)
            shutil.copyfile(package/"stage.json",records/(role+"-stage.json"))
            packages[role] = package
        kit = stage(packages["trial"]/"kit",root/"mixed")
        book = packages["trial"]/"sdcp-contest.ipynb"
        subprocess.run(["sudo","install","-d","-o",str(os.getuid()),"-g",str(os.getgid()),"/kaggle"],check=True)
        subprocess.run(["sudo","install","-m","0444",book,"/entry.ipynb"],check=True)
        subprocess.run([sys.executable,BENCH/"four-color-memory/sequences/save_layouts.py",packages["trial"],
                        records/"saves","--notebook-sha256",releases["trial"]["notebook"]],check=True)
        order = ("trial","selected")
    else:
        packages = {"selected":selected,"trial":trial}
        order = ("selected","trial")
    shutil.copyfile(kit/"games.json",records/"games.json")
    for role in order:
        package = packages[role]
        source = package/"source" if (package/"source").exists() else package/"installed"
        book = current if current and role=="selected" else package/"sdcp-contest.ipynb"
        assert sha256(book.read_bytes()).hexdigest()==releases[role]["notebook"]
        assert sha256((source/"agent.py").read_bytes()).hexdigest()==releases[role]["agent"]
        command = [sys.executable,HERE/"play.py",source,kit,book,records/role]
        if share_cameras and role == order[1]:
            command.extend(["--reuse-camera",records/order[0]])
        with (records/(role+".log")).open("x") as log:
            subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
        print(role,"finished",flush=True)
    target = root/"evidence"
    target.mkdir()
    host = "ubuntu" if hosted else "mac"
    size = archive(records,target/(host+".tar.gz"))
    (target/"archive.json").write_text(json.dumps(size,indent=2)+"\n")
    print(size,flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    cli.add_argument("--hosted",action="store_true")
    cli.add_argument("--share-cameras",action="store_true",help="Reuse matching JPEGs from the first entrant")
    for name in ("kit","selected","trial","current"):
        cli.add_argument("--"+name,type=Path)
    args=cli.parse_args()
    if not args.hosted and any(p is None for p in (args.kit,args.selected,args.trial,args.current)):
        cli.error("A local comparison needs both packages, the current practice notebook and the staged mixed kit")
    session(args.output.resolve(),args.hosted,*(p.resolve() if p is not None else None
                                                for p in (args.kit,args.selected,args.trial,args.current)),
            share_cameras=args.share_cameras)
