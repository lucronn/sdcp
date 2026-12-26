"""Check release file digests and independently re-score the published organizer pictures."""
from hashlib import file_digest
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from long_clock import run as longer_clock
from measure import HERE,measure,read


def extract(archive,destination):
    with tarfile.open(archive) as packed:
        packed.extractall(destination,filter="data")


def verify(release,sdk):
    for name,pin in read(HERE/"archives.json").items():
        file=release/name
        with file.open("rb") as stream:
            assert file.stat().st_size==pin["bytes"] and file_digest(stream,"sha256").hexdigest()==pin["sha256"], name
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        source=root/"source"
        extract(release/"practice-source.tar.gz",source)
        extract(release/"checked-moves.tar.gz",root/"checked")
        for host in ("mac","ubuntu"):
            live=root/host
            extract(release/f"{host}-cameras.tar.gz",live)
            readings=root/f"{host}-analysis"
            result=measure(live,live,sdk,source,readings)
            assert len(result["games"])==6 and result==read(HERE/(host+".json"))
            for file in readings.glob("*.json"):
                assert read(file)==read(root/"checked"/host/file.name), file.name
            if host=="mac":
                repeat=longer_clock(live,live/"long-clock",live,sdk,source,root/"repeat.json")
                assert repeat==read(HERE/"long-clock.json")
    print("Verified both hosts' twelve timed games and the separate two-game completion comparison.")

if __name__=="__main__":
    verify(*(Path(arg).resolve() for arg in sys.argv[1:]))
