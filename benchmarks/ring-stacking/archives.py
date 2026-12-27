"""Archive a host's six games and rescore the extracted pictures and controls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from verify import CASES, verify

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"cavebots/sampled-block-votes/dig-rows/nearby/package.json"
RECORDS=("practice.json","pictures.json","turns.jsonl","submission.parquet","gga_run_details.json")
NAMES=[(role+"-"+case, role, case) for case in CASES for role in ("release","trial")]


def pins():
    return {"release":json.loads(BASE.read_bytes())["notebook"],
            "trial":json.loads((HERE/"package.json").read_bytes())["notebook"]}


def score(games):
    books=pins()
    return {name:verify(games[name],case,books[role]) for name,role,case in NAMES}


def from_archive(archive):
    with TemporaryDirectory() as temp, tarfile.open(archive) as bundle:
        bundle.extractall(temp,filter="data")
        return score({name:Path(temp)/name for name,_,_ in NAMES})


def pack(games,archive):
    cards=score(games)
    with tarfile.open(archive,"x:gz",compresslevel=4) as out:
        for name,_,_ in NAMES:
            root=games[name]
            files=[root/entry for entry in RECORDS]
            index=root/"camera-requests.jsonl"
            if index.is_file():
                files.append(index)
            keys={key for row in json.loads((root/"pictures.json").read_bytes()) for _,key in row["recent"]}
            for key in sorted(keys):
                path=root/"pictures"/(key+".jpg")
                if sha256(path.read_bytes()).hexdigest()!=key:
                    raise ValueError(f"Unexpected camera file {key}")
                files.append(path)
            for p in files:
                out.add(p,str(Path(name)/p.relative_to(root)),recursive=False)
    assert from_archive(archive)==cards
    return cards


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--game",action="append",metavar="NAME=FOLDER",default=[])
    a=parser.parse_args()
    games={name:Path(folder) for name,folder in (entry.split("=",1) for entry in a.game)}
    print(json.dumps(pack(games,a.archive) if games else from_archive(a.archive),indent=2))
