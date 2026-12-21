"""Replay actual 2048 decisions in the two frozen contestants."""

import argparse
import json
import platform
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import thread_time_ns

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "flight-shield-centers/window-reads/candidate.ipynb"
IDS = {
    "installed": "d08e6569aa4d42f8aca8b4be0d18f0a11d6c8ce5f2be292a9a0bf0d99f26257e",
    "trial": "148626a63383ffe1fd418d49f0649afc8aefd9e639285b075e97d9cddc1b559b",
}
RECOVERY_ID = "919aba0f4dd101aa148baffc1252e5bb472663d995a5b221e8eaf5449a3d73f6"


def materialize(role, target):
    raw = PARENT.read_bytes()
    assert sha256(raw).hexdigest() == IDS["installed"]
    book = json.loads(raw)
    target.mkdir()
    for cell in book["cells"]:
        magic, _, source = "".join(cell["source"]).partition("\n")
        if magic.startswith("%%writefile "):
            file = magic.split()[1]
            assert Path(file).name == file
            (target / file).write_text(source)
            if file == "agent.py" and role != "installed":
                patch = {"trial": "reader.patch", "recovery": "recovery.patch"}[role]
                subprocess.run(
                    ["patch", "-s", "-p0", "-i", str(HERE / patch)],
                    check=True,
                    cwd=target,
                )
                cell["source"] = (
                    magic + "\n" + (target / file).read_text()
                ).splitlines(keepends=True)
        if cell["id"] == "native-helpers":
            builder = "".join(cell["source"])
    rebuilt = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(rebuilt).hexdigest() == (
        RECOVERY_ID if role == "recovery" else IDS[role]
    )
    (target / "notebook.ipynb").write_bytes(rebuilt)
    report = builder + "\nimport json\nprint(json.dumps(results))"
    output = subprocess.check_output(
        [sys.executable, "-c", report], cwd=target, text=True
    )
    helpers = json.loads(output.splitlines()[-1])
    missing = [
        name
        for name, built in helpers.items()
        if not built or not (target / name).is_file()
    ]
    if missing:
        raise RuntimeError(
            f"Could not rebuild {', '.join(missing)} on {platform.platform()}"
        )


def worker(run, sdk, module, count, compare_until_change=False):
    sys.path[:0] = [str(module), str(sdk)]
    import agent
    from gga.protocol import Observation, tools

    samples = json.loads((run / "pictures.json").read_bytes())
    rows = [
        json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()
    ]
    assert len(rows) == len(samples)
    if count:
        rows, samples = rows[:count], samples[:count]
        assert len(rows) == count
        assert [r["frame"] for r in rows] == list(range(4, 4 * (count + 1), 4))
    pictures = {}

    def jpeg(key):
        if key not in pictures:
            raw = (run / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            pictures[key] = raw
        return pictures[key]

    info = samples[0]["info"]
    clock_seconds = info["remaining_s"] + samples[0]["seconds"]
    catalog = tools(info["width"], info["height"])
    packets = []
    for sample, row in zip(samples, rows, strict=True):
        assert (sample["image"], sample["frame"]) == (row["image_sha256"], row["frame"])
        current_info = dict(info, remaining_s=round(clock_seconds - row["seconds"], 6))
        packets.append(
            Observation(
                image=jpeg(sample["image"]),
                elapsed_s=row["seconds"],
                info=current_info,
                frames=[(t, jpeg(k)) for t, k in sample["recent"]],
                held=sample["held"],
                last_action=row["previous"],
                frame=row["frame"],
            )
        )
    player = agent.Agent()
    elapsed = 0
    digest = sha256()
    cache = getattr(agent, "read_rgb_merge_tile", None)
    for index, (obs, row) in enumerate(zip(packets, rows, strict=True)):
        start = thread_time_ns()
        action = player.step(obs, catalog)
        elapsed += thread_time_ns() - start
        actual, recorded = [action.tool, action.params], [row["tool"], row["params"]]
        if actual != recorded:
            if not compare_until_change:
                raise AssertionError(f"Control differs at frame {row['frame']}")
            return {
                "matching_prefix": index,
                "first_change": {
                    "frame": row["frame"],
                    "seconds": row["seconds"],
                    "picture": row["image_sha256"],
                    "recorded": recorded,
                    "replayed": actual,
                },
            }
        digest.update(
            json.dumps(
                [row["frame"], action.tool, action.params],
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
            + b"\n"
        )
    if compare_until_change:
        return {"matching_prefix": len(rows), "first_change": None}
    return {
        "frames": len(rows),
        "cpu_ms": elapsed / 1e6,
        "actions_sha256": digest.hexdigest(),
        "cache": cache.cache_info()._asdict() if cache else None,
    }


def compare(run, sdk):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for role in IDS:
            materialize(role, root / role)

        def measure(role, count):
            command = [
                sys.executable,
                __file__,
                str(run),
                str(sdk),
                "--worker",
                str(root / role),
                "--count",
                str(count),
            ]
            return json.loads(subprocess.check_output(command, cwd=root))

        all_turns = {role: measure(role, 0) for role in IDS}
        assert (
            all_turns["installed"]["actions_sha256"]
            == all_turns["trial"]["actions_sha256"]
        )
        pairs = []
        for i in range(8):
            order = list(IDS) if i % 2 == 0 else list(reversed(IDS))
            pair = {role: measure(role, 300) for role in order}
            assert (
                pair["installed"]["actions_sha256"] == pair["trial"]["actions_sha256"]
            )
            pairs.append({role: result["cpu_ms"] for role, result in pair.items()})
        savings = median(1 - p["trial"] / p["installed"] for p in pairs)
        return {
            "host": platform.platform(),
            "python": platform.python_version(),
            "notebooks": IDS,
            "all_turns": all_turns,
            "frames_per_pair": 300,
            "pairs": pairs,
            "median_paired_cpu_saving_percent": round(100 * savings, 2),
            "qualifies_for_live_comparison": savings >= 0.05,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Extracted original game record")
    parser.add_argument("sdk", type=Path, help="Organizer directory containing gga/")
    parser.add_argument("--worker", type=Path)
    parser.add_argument(
        "--compare-until-change",
        action="store_true",
        help="Stop at the first different control on the recorded inputs",
    )
    parser.add_argument("--count", type=int, default=0)
    args = parser.parse_args()
    run, sdk = args.run.resolve(), args.sdk.resolve()
    if args.compare_until_change and not args.worker:
        parser.error("--compare-until-change requires --worker")
    result = (
        worker(run, sdk, args.worker, args.count, args.compare_until_change)
        if args.worker
        else compare(run, sdk)
    )
    print(json.dumps(result, indent=2))
