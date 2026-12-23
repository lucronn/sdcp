"""Keep both complete native receipt trees while storing identical camera files once."""
from argparse import ArgumentParser
import filecmp
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

HOSTS = ("x86_64", "aarch64")


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def file_order(folder):
    # Nearby pictures compress well when they appear in play order.
    pictures = {}
    for trace in sorted(folder.glob("*/turns.json")):
        for row in json.loads(trace.read_bytes()):
            for _, key in row["recent"]:
                pictures[folder / "pictures" / (key + ".jpg")] = None
    stored = {p for p in (folder/"pictures").iterdir() if p.is_file()}
    if not pictures or set(pictures) != stored:
        raise ValueError("Camera inventory differs from the delivered pictures")
    return [*sorted(p for p in folder.rglob("*") if p.is_file() and p not in stored), *pictures]


def pack(originals, output, *, with_probes=False):
    if output.exists():
        raise FileExistsError(output)
    count = shared = saved = 0
    first = {}
    groups = [Path(study) / host for study in ("play", "probe") for host in HOSTS] if with_probes else HOSTS
    with TemporaryDirectory(dir=output.parent) as temporary:
        pending = Path(temporary)/"two-hosts.tar.zst"
        with pending.open("wb") as file, subprocess.Popen(["zstd","-q","-3","--long=23","-T1","-c"],
                stdin=subprocess.PIPE, stdout=file) as process:
            try:
                with tarfile.open(fileobj=process.stdin,mode="w|") as archive:
                    for group in groups:
                        folder = originals/group
                        for path in file_order(folder):
                            name = path.relative_to(originals).as_posix()
                            entry = tarfile.TarInfo(name)
                            if path.parent == folder/"pictures":
                                key = path.stem
                                if digest(path) != key:
                                    raise ValueError(f"Corrupted camera {name}")
                                if key in first:
                                    if not filecmp.cmp(path,originals/first[key],shallow=False):
                                        raise ValueError(f"Camera identity differs at {name}")
                                    entry.type, entry.linkname = tarfile.LNKTYPE, first[key]
                                    archive.addfile(entry)
                                    shared += 1
                                    saved += path.stat().st_size
                                    count += 1
                                    continue
                                first[key] = name
                            entry.size = path.stat().st_size
                            with path.open("rb") as stream:
                                archive.addfile(entry, stream)
                            count += 1
            finally:
                process.stdin.close()
            if process.wait():
                raise RuntimeError("Could not encode native camera archive")
        restored = Path(temporary)/"restored"
        restored.mkdir()
        subprocess.run(["tar","--zstd","-xf",pending,"-C",restored],check=True)
        before = {p.relative_to(originals) for group in groups for p in (originals/group).rglob("*") if p.is_file()}
        after = {p.relative_to(restored) for p in restored.rglob("*") if p.is_file()}
        if after != before or len(after) != count:
            raise ValueError("Restored file inventory differs")
        for name in sorted(before):
            if not filecmp.cmp(originals/name,restored/name,shallow=False):
                raise ValueError(f"Restored bytes differ at {name}")
            if name.parent.name=="pictures" and not (restored/name).samefile(restored/first[name.stem]):
                raise ValueError(f"Shared camera file not restored at {name}")
        pending.replace(output)
    return {"verified_files":count,"distinct_jpegs":len(first),"shared_jpegs":shared,
            "uncompressed_duplicate_bytes_saved":saved,"bytes":output.stat().st_size,"sha256":digest(output)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("originals",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--with-probes", action="store_true")
    args=parser.parse_args()
    print(json.dumps(pack(args.originals,args.output,with_probes=args.with_probes),indent=2))
