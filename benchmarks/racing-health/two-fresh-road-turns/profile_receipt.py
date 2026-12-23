"""Check the paired Linux timings against their published archive and the Mac action traces."""

import json
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from experiment import HERE, PARENT, read
from race_archives import unpack_archive
from speed_replay import signature, summarize


def verify(archive, entry, scratch):
    with TemporaryDirectory(dir=scratch) as tmp:
        out = Path(tmp) / "evidence"
        unpack_archive(entry, archive, out)
        host = read(out / "host.json")
        assert (host["case"], host["os"], host["machine"], str(host["run"])) == (
            "profile-search",
            "Linux",
            "x86_64",
            str(entry["run"]),
        )
        assert (
            host["stage"]["verified_files"] == 102
            and host["stage"]["notebook"] == read(PARENT / "release.json")["notebook"]
        )
        assert host["builds"] == read(HERE / "speed-builds.json")
        data = read(out / "timings.json")
    assert (
        data["system"] == "Linux"
        and data["machine"] == host["machine"]
        and len(data["rounds"]) == 6
    )
    assert summarize(data["rounds"]) == data["summary"]
    assert signature(data["rounds"][0]["original"]) == signature(
        read(HERE / "timings.json")["rounds"][0]["original"]
    )
    return data


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("scratch", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = verify(a.archive, read(HERE / "linux-profile.json"), a.scratch)
    dest = HERE / "timings-linux.json"
    if a.check:
        assert data == read(dest)
    else:
        dest.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(data["summary"])
