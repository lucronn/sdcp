"""Build the portable practice source for the frozen sequence notebook."""
from argparse import ArgumentParser
from gzip import GzipFile
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from capture import HERE, IDS, SOURCE, digest


def package(base, output):
    if digest(base)!=SOURCE:
        raise ValueError("Unexpected base practice source")
    with TemporaryDirectory() as name:
        root=Path(name)
        with tarfile.open(base) as archive:
            archive.extractall(root,filter="data")
        subprocess.run(["patch","-p1","-i",HERE/"sequence.patch"],cwd=root,check=True)
        suite=HERE/"test_flash_sequence.py"
        (root/"tests"/suite.name).write_bytes(suite.read_bytes())
        assert digest(root/"agent.py")==IDS["trial"]["agent"]
        with output.open("wb") as raw, GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as zipped:
            with tarfile.open(fileobj=zipped,mode="w|",format=tarfile.GNU_FORMAT) as archive:
                for path in sorted(root.rglob("*")):
                    if path.is_file():
                        member=tarfile.TarInfo(path.relative_to(root).as_posix())
                        member.mode=0o644
                        member.size=path.stat().st_size
                        with path.open("rb") as stream:
                            archive.addfile(member,stream)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("base",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    package(args.base,args.output)
