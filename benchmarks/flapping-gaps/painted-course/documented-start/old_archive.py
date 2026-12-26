"""Pack or independently reopen the four earlier course comparisons."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

from old_courses import HERE, STUDY, FLIGHT, run


def archive(path,kit,inputs):
    prior=json.loads((STUDY/"earlier-results.json").read_bytes())
    changed=[k.removesuffix("-after") for k,v in prior.items() if v["status"]=="different_action"]
    if inputs:
        original,current=map(Path,inputs)
        with TemporaryDirectory() as temp:
            stage=Path(temp)
            (stage/"dev-3").symlink_to((original/"dev-3").resolve())
            for name in changed:
                for folder,key in ((original,name+"-after"),(current,"game-"+name)):
                    (stage/key).symlink_to((folder/key).resolve())
            pack=run_path(str(FLIGHT/"court-and-opening/pack_cameras.py"))["pack"]
            print(json.dumps(pack(stage,path,{p.name for p in stage.iterdir()})),file=sys.stderr)
    with TemporaryDirectory() as temp,tarfile.open(path) as tar:
        root=Path(temp)
        tar.extractall(root,filter="data")
        if run(root,root,kit)!=json.loads((HERE/"older-live.json").read_bytes()):
            raise ValueError("Restored older course measurements differ")
    with path.open("rb") as stream:
        return {"sha256":file_digest(stream,"sha256").hexdigest(),"bytes":path.stat().st_size,"restored":True}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("kit",type=Path)
    cli.add_argument("--pack",nargs=2,metavar=("SELECTED_CAMERAS","CURRENT_CAMERAS"))
    args=cli.parse_args()
    print(json.dumps(archive(args.archive,args.kit,args.pack),indent=2))
