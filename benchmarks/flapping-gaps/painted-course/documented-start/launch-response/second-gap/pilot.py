"""Build a timing-only follow-up from the verified first-flap source archive."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BEFORE = "        ceiling = gates[0][2] if gates else 0\n"
AFTER = BEFORE + """        if (fast_fall and self.arc.rise is not None and len(gates) >= 2
                and gates[0][0] <= x+bw and gates[1][3] < ceiling+bh):
            # Leave a high opening near its upper side when the next lower
            # rim is already visible above it. Reserve room for a whole flap.
            bottom = min(bottom, max(gates[1][3], ceiling+self.arc.rise+1.5*bh))
"""


def build(package, dest):
    expected = json.loads((HERE.parent/"package.json").read_bytes())
    if sha256(package.read_bytes()).hexdigest()!=expected["source"]:
        raise ValueError("Unexpected first-flap source archive")
    src = dest/"src"
    src.mkdir(parents=True)
    with tarfile.open(package) as tar:
        tar.extractall(src,filter="data")
    path=src/"flap_flight.py"
    code=path.read_text()
    if code.count(BEFORE)!=1:
        raise ValueError("Expected the current lower-rim selection")
    path.write_text(code.replace(BEFORE,AFTER))
    book=dest/"pilot.ipynb"
    subprocess.run([sys.executable,src/"build_submission.py",book],check=True)
    return sha256(book.read_bytes()).hexdigest()


if __name__ == "__main__":
    print(build(*map(Path,sys.argv[1:])))
