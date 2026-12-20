"""Compare the recorded native helper files and every named Mach-O section on the Mac."""

from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import tarfile

HERE = Path(__file__).resolve().parent


def sections(raw):
    assert unpack_from("<I", raw)[0] == 0xFEEDFACF
    ncmds = unpack_from("<I", raw, 16)[0]
    offset = 32
    result = {}
    for _ in range(ncmds):
        cmd, size = unpack_from("<II", raw, offset)
        assert size >= 8 and offset + size <= len(raw)
        if cmd == 0x19:
            n = unpack_from("<I", raw, offset + 64)[0]
            assert size == 72 + 80 * n
            for i in range(n):
                addr = offset + 72 + i * 80
                name, segment, _, length, start = unpack_from("<16s16sQQI", raw, addr)
                key = (segment.rstrip(b"\0") + b"," + name.rstrip(b"\0")).decode(
                    "ascii"
                )
                assert key not in result and start + length <= len(raw)
                result[key] = sha256(raw[start : start + length]).hexdigest()
        offset += size
    assert "__TEXT,__text" in result
    return result


def check():
    with tarfile.open(HERE / "mac-helpers.tar.xz") as tape:
        mac = json.loads((HERE / "mac-libraries.json").read_bytes())
        assert len(mac["control"]) == 6 and mac["control"].keys() == mac["trial"].keys()
        names = {}
        for name, old in mac["control"].items():
            sides = []
            for role in ("control", "trial"):
                raw = tape.extractfile(role + "/" + name).read()
                assert sha256(raw).hexdigest() == mac[role][name]
                sides.append(sections(raw))
            names[name] = dict(
                same_file=old == mac["trial"][name],
                same_sections=sides[0] == sides[1],
                sections=sorted(sides[0]),
            )
    linux = json.loads((HERE / "linux-libraries.json").read_bytes())
    assert linux["control"].keys() == mac["control"].keys() == linux["trial"].keys()
    return dict(mac=names, linux_all_files_identical=linux["control"] == linux["trial"])


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
