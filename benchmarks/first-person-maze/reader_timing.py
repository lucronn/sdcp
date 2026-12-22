"""Compare original decisions, floor readings, thumbnail counts and full decision CPU."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "moving-lanes/transfer/color-reads"))
from measure import sample
from replay import replay

PINS = {"earlier": "e2ed99fbb7e9c7b40a18e30ef0859f98f61e4b7ab7ef9e47179113adb43f1481",
        "revised": "0445e0538e04e9262b5a4191c603078f862ffe4cca958f0b56fd041348b05dd9"}


def verify_source(source, role):
    with TemporaryDirectory() as tmp:
        notebook = Path(tmp) / "rebuilt.ipynb"
        subprocess.run([sys.executable, "build_submission.py", notebook], cwd=source, check=True)
        assert sha256(notebook.read_bytes()).hexdigest() == PINS[role]


def audit(source, other, kit, camera):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    import corridor
    spec = spec_from_file_location("other_floor_reader", other / "corridor.py")
    other_reader = module_from_spec(spec)
    spec.loader.exec_module(other_reader)
    original = corridor.profile
    count = 0

    def checked(image, box, floor):
        nonlocal count
        answer = original(image, box, floor)
        assert other_reader.profile(image, box, floor) == answer
        count += 1
        return answer

    with patch.object(corridor, "profile", checked), patch.object(
            agent, "game_thumbnail", wraps=agent.game_thumbnail) as decoded:
        result = replay(source, kit, camera)
    assert result["turns"] == result["matching"] and result["first_difference"] is None and count > 0
    return {"controls": result, "thumbnail_decodes": decoded.call_count, "matching_profiles": count}


def compare(earlier, revised, kit, recording):
    assert json.loads((recording / "practice.json").read_bytes())["notebook_sha256"] == PINS["earlier"]
    sources = {"earlier": earlier, "revised": revised}
    samples, audits = {role: [] for role in sources}, {}
    for role, src in sources.items():
        verify_source(src, role)
        other = revised if role == "earlier" else earlier
        audits[role] = json.loads(subprocess.check_output([sys.executable, __file__, src, other, kit,
                                                          recording, "--audit"]))
    assert audits["earlier"]["matching_profiles"] == audits["revised"]["matching_profiles"]
    assert audits["earlier"]["thumbnail_decodes"] >= audits["revised"]["thumbnail_decodes"]
    for pair in range(5):
        for role in (("earlier", "revised") if pair % 2 == 0 else ("revised", "earlier")):
            row = json.loads(subprocess.check_output([sys.executable, __file__, sources[role], revised,
                                                      kit, recording, "--worker"]))
            assert row["controls"] == audits[role]["controls"]
            samples[role].append(row)
    assert len({row["camera_sha256"] for group in samples.values() for row in group}) == 1
    cpu = {r: median(x["cpu_ms"] for x in rows) for r, rows in samples.items()}
    tail = {r: median(x["p95_ms"] for x in rows) for r, rows in samples.items()}
    reduction = 1 - cpu["revised"] / cpu["earlier"]
    return {"notebooks": PINS, "camera": recording.name, "platform": platform.platform(),
            "python": platform.python_version(), "clock": "thread_time_ns inside Agent.step",
            "audit": audits, "samples": samples, "median_cpu_ms": cpu, "median_p95_ms": tail,
            "reduction": reduction, "passed": reduction >= .15 and tail["revised"] <= 1.05 * tail["earlier"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("source", "other", "kit", "recording"):
        cli.add_argument(field, type=lambda x: Path(x).resolve())
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument("--audit", action="store_true")
    modes.add_argument("--worker", action="store_true")
    args = cli.parse_args()
    if args.audit:
        result = audit(args.source, args.other, args.kit, args.recording)
    elif args.worker:
        result = sample(args.source, args.kit, args.recording)
    else:
        result = compare(args.source, args.other, args.kit, args.recording)
    print(json.dumps(result, indent=2))
