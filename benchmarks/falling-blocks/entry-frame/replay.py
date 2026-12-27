"""Compare the selected and entry-only readers on the same delivered images."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import groupby
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
RECORDS = HERE.parent / "placement/double-descent"
CASES = {
    "confirmed/mac-candidate": [2076],
    "confirmed/linux-candidate": [1932, 3156],
    "initial/mac-previous": [],
    "unseen/linux-previous": [],
}


def load(name, path):
    spec = spec_from_file_location(name, path / "falling_blocks.py")
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def packets(path):
    with tarfile.open(path) as archive:
        data = {f.name: archive.extractfile(f).read() for f in archive if f.isfile()}
    turns = list(map(json.loads, data["turns.jsonl"].splitlines()))
    rows = json.loads(data["pictures.json"])
    assert len(rows) == len(turns) == 899
    info = rows[0]["info"]
    pictures = {k[9:-4]: v for k, v in data.items() if k.startswith("pictures/") and k.endswith(".jpg")}
    assert all(sha256(image).hexdigest() == key for key, image in pictures.items())
    for i, (row, turn) in enumerate(zip(rows, turns, strict=True), 1):
        assert row["frame"] == turn["frame"] == i * 4
        assert row["image"] == turn["image_sha256"] == row["recent"][-1][1]
        obs = SimpleNamespace(
            frame=row["frame"], elapsed_s=row["seconds"], held=row["held"],
            info=info, image=pictures[row["image"]], last_action=turn["previous"],
            frames=[(t, pictures[k]) for t, k in row["recent"]],
        )
        yield obs, (turn["tool"], turn["params"])


def examine(path, old, new, expected):
    actions = [[], []]
    recoveries = []
    divergence = None
    for obs, logged in packets(path):
        if not actions[0]:
            keys = old.block_keys(obs.info["controls"], obs.info["description"])
            selected, reader = old.BlockPlayer(keys), new.BlockPlayer(keys)
        before = reader.pile
        a = selected.decide(obs)
        b = reader.decide(obs)
        actions[0].append(a)
        actions[1].append(b)
        if divergence is None and a != logged:
            divergence = obs.frame
        if obs.frame in expected:
            assert a == ("skip", {}) and b == ("press_key", {"key": keys[2]})
            assert selected.pile == before and before < reader.pile
            assert len(reader.pile - before) == len(reader.previous_cells - reader.pile) == 4
            seconds, jpeg = next((t, j) for t, j in reversed(obs.frames) if j != obs.image)
            recoveries.append(dict(
                decision_frame=obs.frame, entry_frame=round(seconds * obs.info["fps"]),
                entry_jpeg=sha256(jpeg).hexdigest(), current_jpeg=sha256(obs.image).hexdigest(),
                fixed=sorted(reader.pile - before), piece=sorted(reader.previous_cells - reader.pile),
                selected=a, entry_only=b,
            ))

    def waits(replies):
        long = []
        offset = 1
        for idle, group in groupby(replies, key=lambda action: action == ("skip", {})):
            count = len(list(group))
            if idle and count >= 20:
                long.append(dict(frame=offset * 4, decisions=count))
            offset += count
        return long

    previous, current = actions
    differences = [4 * i for i, (a, b) in enumerate(zip(previous, current, strict=True), 1) if a != b]
    assert [w["frame"] for w in waits(previous)] == expected
    assert not waits(current)
    assert [r["decision_frame"] for r in recoveries] == expected
    assert (differences[:1] == expected[:1]) and (expected or previous == current)
    return dict(archive=sha256(path.read_bytes()).hexdigest(), turns=len(previous),
                first_selected_change_from_recording=divergence,
                first_recovery_change=differences[:1], changed_replies=len(differences),
                selected_waits=waits(previous), entry_waits=waits(current), recoveries=recoveries)


def verify(selected):
    sys.path.insert(0, str(selected))
    with TemporaryDirectory() as work:
        root = Path(work)
        original = (selected / "falling_blocks.py").read_bytes()
        (root / "falling_blocks.py").write_bytes(original)
        subprocess.run(["git", "apply", HERE / "entry.patch"], cwd=root, check=True)
        old = load("selected", selected)
        new = load("entry_only", root)
        return {
            "selected": sha256(original).hexdigest(),
            "entry_only": sha256((root / "falling_blocks.py").read_bytes()).hexdigest(),
            "archives": {
                case: examine(RECORDS / (case + ".tar.xz"), old, new, expected)
                for case, expected in CASES.items()
            },
        }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("selected", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report = verify(args.selected.resolve())
    if args.check:
        assert json.loads(json.dumps(report)) == json.loads((HERE / "replay.json").read_bytes())
    else:
        print(json.dumps(report, indent=2))
