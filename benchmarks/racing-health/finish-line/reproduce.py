"""Restore the first race attempts from checked release downloads and replay both participants."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

from race import BENCH,HERE,ROLES,read,stage
from compare import compare


def reproduce(host,case,cache,root,local=None):
    expected=read(HERE/(host+".json"))[case]
    assets=read(HERE/"archives.json")
    verify=run_path(str(BENCH/"maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    cache.mkdir(parents=True,exist_ok=True)
    stage(root,local)
    evidence=root/"evidence"
    evidence.mkdir()
    names=([f"ubuntu-stock-{role}.tar.gz" for role in ROLES] if case=="stock"
           else [f"{host}-{case}.tar.gz"])
    for name in names:
        packed=verify(cache,assets["release"],name,assets["files"])
        with tarfile.open(packed) as archive:
            archive.extractall(root,filter="data")
    for role in ROLES:
        subprocess.run([sys.executable,HERE/"race.py",root,case,"--score",role],check=True)
    result=compare(case,{r:root/(case+"-"+r) for r in ROLES},{r:read(evidence/(r+".json")) for r in ROLES})
    if result!=expected:
        raise ValueError("The restored first attempt differs from its published scorecard")
    return result


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("host",choices=("mac","ubuntu"))
    cli.add_argument("case",choices=read(HERE/"courses.json"))
    for name in ("cache","root"):cli.add_argument(name,type=lambda p:Path(p).resolve())
    cli.add_argument("--local",nargs=3,type=lambda p:Path(p).resolve(),metavar=("BASE","TRIAL","KIT"))
    a=cli.parse_args()
    if a.host=="mac" and a.case!="development":cli.error("The Mac played the development finish.")
    r=reproduce(a.host,a.case,a.cache,a.root,a.local)
    print(a.host,a.case,r["checks"])
