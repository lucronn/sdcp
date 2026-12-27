"""Pack the control ledgers, score rows and original outcome pictures for a group of real games."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tarfile

LEDGERS = {"practice.json", "turns.jsonl", "submission.parquet", "orders.json"}
PICTURES = ("order-", "counter-", "cave-dig-", "cave-battle-", "cave_build_", "decision-")


def pack(root, destination, cases):
    wanted={}
    with destination.open("xb") as result, subprocess.Popen(
            ["zstd","-q","-9","--long=26","-c"],stdin=subprocess.PIPE,stdout=result) as process:
        with tarfile.open(fileobj=process.stdin,mode="w|") as tar:
            for case in cases:
                for role in (("parent","trial") if case=="april" else ("selected","trial")):
                    folder=root/case/role
                    files=[p for p in sorted(folder.iterdir()) if p.is_file() and
                           (p.name in LEDGERS or p.suffix in (".jpg",".png") and p.name.startswith(PICTURES))]
                    assert LEDGERS <= {p.name for p in files}
                    for path in files:
                        name=str(path.relative_to(root))
                        wanted[name]=sha256(path.read_bytes()).hexdigest()
                        info=tarfile.TarInfo(name)
                        info.size=path.stat().st_size
                        with path.open("rb") as infile:
                            tar.addfile(info,infile)
        process.stdin.close()
        if process.wait():
            raise ValueError("Could not compress game evidence")
    with subprocess.Popen(["zstd","-dc",destination],stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout,mode="r|") as tar:
            for info in tar:
                assert info.isfile() and sha256(tar.extractfile(info).read()).hexdigest()==wanted.pop(info.name)
        assert not wanted and process.wait()==0
    return dict(file=destination.name,bytes=destination.stat().st_size,sha256=sha256(destination.read_bytes()).hexdigest())


if __name__=="__main__":
    print(json.dumps(pack(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:]),indent=2))
