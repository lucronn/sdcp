"""Verify the download and re-score the original pictures, with no game process running."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from measure import main as measure
from repeat import compare as compare_repeat

HERE = Path(__file__).resolve().parent

def verify(release, sdk):
    for name,record in json.loads((HERE/"archives.json").read_bytes()).items():
        path = release/name
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==record["sha256"] and path.stat().st_size==record["bytes"], name
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        for name,folder in (("organizer-cameras.tar.gz","live"),("practice-source.tar.gz","source"),
                            ("checked-moves.tar.gz","analysis")):
            with tarfile.open(release/name) as archive:
                archive.extractall(root/folder,filter="data")
        measure(root/"live",sdk,root/"source",root/"readings")
        assert (root/"readings/results.json").read_bytes()==(HERE/"results.json").read_bytes()
        for file in (root/"readings").glob("*.json"):
            assert file.read_bytes()==(root/"analysis/numbered-boards"/file.name).read_bytes(), file.name
        compare_repeat(root/"live",root/"live/repeat",sdk,root/"source",root/"repeat.json")
        assert (root/"repeat.json").read_bytes()==(HERE/"click-repeat.json").read_bytes()
    print("Download verified, ten game ledgers and the separate mouse repeat reproduced.")

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("release",type=Path)
    parser.add_argument("organizer",type=Path)
    a=parser.parse_args()
    verify(a.release.resolve(),a.organizer.resolve())
