"""Register complete, independently replayed reference paths before the eight native races."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sideways-before-up"))
from portable_results import fingerprint
from freeze import read, replay, unpack_archive


def expected(probes, prior, player, kit, scratch):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    diagnostic = HERE.parent / "shorter-sideways-turns"
    previous = HERE.parent / "sideways-before-up"
    measures = read(diagnostic / "results.json")
    tested = measures["portable_cap"]
    assert tested in ("one", "two")
    old = read(previous / "results.json")
    out = {}
    for road in read(HERE / "courses.json")["primary"]:
        if road in measures["roads"]:
            case = tested + "-" + road
            key = measures["selected"][case]
            group, _ = key.split("/")
            item = read(diagnostic / "archives.json")[group][case]
            path = probes / item["asset"]
            role = "player"
            result = measures["attempts"][key]
        else:
            group = old["roads"][road]["selected"]
            item = read(previous / "archives.json")["groups"][group][road]
            path = prior / item["asset"]
            role = "trial"
            result = old["roads"][road]["attempts"][group][role]
        with TemporaryDirectory(dir=scratch) as tmp:
            folder = Path(tmp) / "capture"
            unpack_archive(item, path, folder)
            race = folder / (road + "-" + role)
            same = replay(race)
            entry = {
                "source_asset": item["asset"],
                "source_sha256": item["sha256"],
                "replies_replayed": same["decisions"],
                "disagreements": same["changes"],
            }
            if not same["changes"]:
                entry.update(
                    fingerprint=fingerprint(race),
                    expected_best=result["best"],
                    expected_crashes=len(result["cards"]),
                )
            out[road] = entry
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    names = ("probes", "prior", "player", "kit", "scratch")
    for n in names:
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    out = expected(*(getattr(a, n).resolve() for n in names))
    dest = HERE / "expected-paths.json"
    if a.check:
        assert read(dest) == out
    else:
        dest.write_text(json.dumps(out, indent=2) + "\n")
    print(
        {n: (len(d["disagreements"]), d.get("expected_best")) for n, d in out.items()}
    )
