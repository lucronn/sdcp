"""Reopen the published camera archives and repeat the Mac and Ubuntu comparisons."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json,tarfile
from mac import CASES as MAC
from native import CASES as LINUX,HERE,STUDY,load
from score import audit
from audit import templates
from ubuntu_scores import references


def verify(bundle, platform, old_mac, old_linux, sdk, pack_root=None):
    if platform not in ("mac","ubuntu"):
        raise ValueError("Unknown camera platform")
    cases=MAC if platform=="mac" else LINUX
    refs=templates(old_mac) if platform=="mac" else references(old_linux,old_mac)
    report={}
    if pack_root is not None:
        names=[f"{n}-{role}" for n,*_ in cases for role in ("parent","revised")]
        report["packed"]=run_path(str(STUDY.parent/"court-and-opening/pack_cameras.py"))["pack"](pack_root,bundle,names)
    with TemporaryDirectory() as tmp,tarfile.open(bundle) as arch:
        root=Path(tmp)
        arch.extractall(root,filter="data")
        measured=audit(root,sdk,refs,cases)
    if measured!=load(HERE/(platform+"-results.json")):
        raise ValueError(f"{platform} archive yields different results")
    with bundle.open("rb") as stream:
        report.update(bytes=bundle.stat().st_size,sha256=file_digest(stream,"sha256").hexdigest(),restored=True)
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("bundle",type=Path)
    cli.add_argument("platform",choices=("mac","ubuntu"))
    for name in ("old_mac","old_linux","sdk"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--pack-root",type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
