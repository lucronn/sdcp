"""Read the independent game's Ubuntu archive with native printed-digit samples."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from independent_score import reference, read_score

HERE=Path(__file__).resolve().parent

def read_linux(archive,kit):
    sys.path[:0]=[str(kit),str(HERE.parents[1]/"unfamiliar-paddle")]
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    with TemporaryDirectory() as temp:
        root=Path(temp)
        with tarfile.open(archive) as tar:tar.extractall(root,filter="data")
        refs=reference(root/"revised")
        result={}
        for name in ("previous","revised"):
            folder=root/name
            summary=json.loads((folder/"practice.json").read_bytes())
            steps=sum(1 for _ in camera_turns(folder,summary["steps"],serialize))
            row=read_score(folder,refs)
            row.update(steps=steps,seed=summary["seed"],
                       failures={k:summary[k] for k in ("agent_errors","refused","dropped")})
            result[name]=row
    assert all(row["steps"]==149 and row["camera_frames"]==596 and row["unreadable"]==0
               and not any(row["failures"].values()) for row in result.values())
    assert result["previous"]["seed"]==result["revised"]["seed"]
    return {"run":52012877872,"archive_sha256":sha256(archive.read_bytes()).hexdigest(),"games":result}

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path);cli.add_argument("kit",type=Path)
    print(json.dumps(read_linux(**vars(cli.parse_args())),indent=2))
