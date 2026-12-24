"""Check public archive digests and recompute both scorecards from the original cameras."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from audit import measure
from stage_roster import HERE, read
from storage import compare, live


def extract(archives, file, receipt, destination):
    path = archives/file
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==receipt["sha256"]
    assert path.stat().st_size==receipt["archive_bytes"]
    with tarfile.open(path) as source:
        source.extractall(destination,filter="data")


def check(archives,scratch,tessdata=None):
    manifest=read(HERE/"archives.json")
    for host in ("mac","ubuntu"):
        file=host+".tar.gz"
        with TemporaryDirectory(dir=scratch) as tmp:
            root=Path(tmp)
            records=root/"records"
            extract(archives,file,manifest[file],records)
            report=measure(records)
            assert json.loads(json.dumps(report))==read(HERE/(host+".json"))
            if host=="ubuntu":
                assert set(report["offline_saves"])=={"nested","flat"}
                key=read(HERE/"ubuntu-win-text.json")["picture_sha256"]
                original=records/"selected/games/warehouse/pictures"/(key+".jpg")
                assert original.read_bytes()==(HERE/"ubuntu-warehouse-win.jpg").read_bytes()
                if tessdata:
                    from read_win import read_terminal
                    terminal=read_terminal(records,tessdata)
                    assert terminal["picture_sha256"]==read(HERE/"ubuntu-win-text.json")["picture_sha256"]
                    print(terminal["engine"],terminal["text"].splitlines()[0],flush=True)
            else:
                storage=compare(records,root/"reconstructed")
                saved=read(HERE/"storage-mac.json")
                for game,actual in storage["games"].items():
                    for metric in ("selected_manifest","trial_manifest","selected_files","trial_files","shared_files","shared_jpeg_bytes"):
                        assert actual[metric]==saved["games"][game][metric]
                race=root/"live"
                file="mac-live-reuse.tar.gz"
                extract(archives,file,manifest[file],race)
                assert live(race,records/"selected/games/off_line",check_inodes=False)==read(HERE/"live-storage.json")
                print("Mac camera storage reduction on this filesystem:",round(100*storage["fraction_saved"],1),"%")
            print(host,"verified",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("archives",type=Path)
    cli.add_argument("--scratch",type=Path,help="Writable directory for temporary extraction and recording")
    cli.add_argument("--tessdata",type=Path,help="Also read the Linux win image with the pinned English OCR model")
    args=cli.parse_args()
    check(args.archives,args.scratch,args.tessdata)
