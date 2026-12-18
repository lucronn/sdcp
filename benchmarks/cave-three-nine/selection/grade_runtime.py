"""Read the original Cavebots JPEGs with the participant and observer selected for practice."""

import argparse
import gzip
import importlib.util
import json
import sys
import tarfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(jpeg, x, agent, observer):
    board = agent.cave_image(jpeg, bands=True, resource_first=True)
    hud = agent.cave_ink(board.crop((0, 498, 960, 526)))
    field = hud.crop((x, 0, x + 80, hud.height))
    return {
        "mask": sha256(field.tobytes()).hexdigest(),
        "agent": agent.cave_number(hud, x),
        "observer": observer.cave_number(hud, x),
    }


def grade(runtime, observer_file, repository, mode):
    ids = json.loads((HERE / "identity.json").read_bytes())
    sys.path.insert(0, str(runtime.resolve()))
    import agent

    source = sha256(Path(agent.__file__).read_bytes()).hexdigest()
    observer_hash = sha256(observer_file.read_bytes()).hexdigest()
    assert source == ids[mode + "_agent"] and observer_hash == ids[mode + "_observer"]
    spec = importlib.util.spec_from_file_location("graded_observer", observer_file)
    observer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observer)
    bench = repository / "benchmarks"
    samples = json.loads((bench / "cave-three-nine/fresh-labels.json").read_bytes())
    fields = []
    for sample in samples:
        jpeg = (repository / sample["path"]).read_bytes()
        assert sha256(jpeg).hexdigest() == sample["source"]
        result = read(jpeg, sample["x"], agent, observer)
        assert result["mask"] == sample["mask"]
        fields.append(
            {
                "id": sample["id"],
                "source": sample["source"],
                "label": sample["printed"],
                **result,
            }
        )
    assert len({row["mask"] for row in fields}) == len(fields) == 104
    reported = []
    previous = bench / "cave-counter-reuse"
    hashes = {
        r["frame"]: r["jpeg"]
        for r in json.loads(
            gzip.decompress((previous / "mac/pixels.json.gz").read_bytes())
        )
    }
    with tarfile.open(previous / "iron-pictures.tar.xz") as archive:
        for member in archive:
            data = archive.extractfile(member).read()
            frame = int(Path(member.name).stem)
            assert sha256(data).hexdigest() == hashes[frame]
            result = read(data, 416, agent, observer)
            assert (
                result["agent"]
                == result["observer"]
                == (13 if mode == "candidate" else 19)
            )
            reported.append({"frame": frame, "source": hashes[frame], **result})
    assert len({r["frame"] for r in reported}) == 32
    return {
        "source": source,
        "observer": observer_hash,
        "fields": fields,
        "reported": reported,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "observer_file", "repository"):
        p.add_argument(name, type=Path)
    p.add_argument("mode", choices=("parent", "candidate"))
    args = p.parse_args()
    print(
        json.dumps(
            grade(args.runtime, args.observer_file, args.repository, args.mode),
            indent=2,
        )
    )
