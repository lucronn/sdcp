"""Compare complete decisions and score-strip masks on the selected notebook's own eight races."""

from argparse import ArgumentParser
from contextlib import nullcontext
from hashlib import sha256
import gzip
import importlib.util
import json
import platform
from pathlib import Path
from statistics import median, quantiles
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, thread_time_ns
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "refill-reach"),
    str(HERE.parent / "visible-lookahead"),
]
from reach import read, load_packets, CATALOG
from race_archives import unpack_archive


def one(race, player, kit, role, original=None):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    pins = read(HERE / "builds.json")
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pins[role]["agent"]
    assert (
        read(race / "practice.json")["notebook_sha256"] == pins["release"]["notebook"]
    )
    records = {
        r["frame"]: [r["tool"], r["params"]]
        for line in (race / "turns.jsonl").read_bytes().splitlines()
        for r in [json.loads(line)]
    }
    assert list(records) == list(range(4, 2400, 4))
    checked = 0
    if original:
        spec = importlib.util.spec_from_file_location(
            "score_strip_original", original / "agent.py"
        )
        baseline = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = baseline
        spec.loader.exec_module(baseline)
        assert (
            sha256(Path(baseline.__file__).read_bytes()).hexdigest()
            == pins["release"]["agent"]
        )
        real = agent.race_pickups_under_score

        def compare(blue):
            nonlocal checked
            before = blue.tobytes()
            expected = baseline.race_pickups_under_score(blue)
            value = real(blue)
            assert (expected.mode, expected.size, expected.tobytes()) == (
                value.mode,
                value.size,
                value.tobytes(),
            )
            assert blue.tobytes() == before and ((expected is blue) == (value is blue))
            checked += 1
            return value

        context = patch.object(agent, "race_pickups_under_score", compare)
    else:
        context = nullcontext()
    driver = agent.Agent()
    catalog = None
    cpu = []
    wall = []
    with context:
        for packet, restore in load_packets(race):
            obs = restore()
            catalog = packet.get(CATALOG, catalog)
            start = perf_counter_ns()
            clock = thread_time_ns()
            action = driver.step(obs, catalog)
            cpu.append(thread_time_ns() - clock)
            wall.append(perf_counter_ns() - start)
            assert [action.tool, action.params] == records[obs.frame]
    assert len(cpu) == 599
    return (
        {"cpu_ns": cpu, "wall_ns": wall}
        if original is None
        else {"matched_replies": len(cpu), "identical_masks": checked}
    )


def summarize(data):
    stats = {}
    for role in ("release", "trial"):
        totals = []
        elapsed = []
        mids = []
        tails = []
        for n in range(4):
            cpus = [
                v / 1e6
                for road in data["roads"].values()
                for v in road["pairs"][n][role]["cpu_ns"]
            ]
            walls = [
                v / 1e6
                for road in data["roads"].values()
                for v in road["pairs"][n][role]["wall_ns"]
            ]
            assert len(cpus) == len(walls) == 8 * 599
            totals.append(sum(cpus))
            elapsed.append(sum(walls))
            mids.append(median(cpus))
            tails.append(quantiles(cpus, n=100, method="inclusive")[94])
        stats[role] = {
            "total_cpu_ms": median(totals),
            "total_wall_ms": median(elapsed),
            "median_step_cpu_ms": median(mids),
            "p95_step_cpu_ms": median(tails),
            "paired_total_cpu_ms": totals,
        }
    return {
        "host": data["host"],
        "timing": stats,
        "roads": {
            k: {"audit": v["audit"], "orders": v["orders"], "seed": v["seed"]}
            for k, v in data["roads"].items()
        },
        "clock": "Full Agent.step after observation restoration, thread CPU and wall time, four alternating pairs per road.",
    }


def pass_from_clean_process(race, player, kit, role, out, *, compare=None):
    command = [sys.executable, __file__, "pass", race, player, kit, role, out]
    if compare:
        command.extend(["--baseline", compare])
    subprocess.run(command, check=True)
    return read(out)


def benchmark(assets, baseline, trial, kit, out):
    p = HERE.parent / "shorter-sideways-driver"
    players = {"release": baseline, "trial": trial}
    data = {
        "host": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "machine": platform.machine(),
        },
        "roads": {},
    }
    for i, (name, row) in enumerate(read(p / "results.json")["roads"].items()):
        assert row["complete"]
        item = read(p / "archives.json")["groups"][row["selected"]][name]
        with TemporaryDirectory(dir=out) as tmp:
            root = Path(tmp)
            pair = root / name
            unpack_archive(item, assets / item["asset"], pair)
            race = pair / (name + "-release")

            sample = root / "sample.json"
            audit = pass_from_clean_process(
                race, trial, kit, "trial", sample, compare=baseline
            )
            orders = []
            pairs = []
            for j in range(4):
                order = (
                    ["release", "trial"] if (i + j) % 2 == 0 else ["trial", "release"]
                )
                orders.append(order)
                pairs.append(
                    {
                        role: pass_from_clean_process(
                            race, players[role], kit, role, sample
                        )
                        for role in order
                    }
                )
            data["roads"][name] = {
                "seed": row["seed"],
                "orders": orders,
                "pairs": pairs,
                "audit": audit,
            }
        print("Timed both frozen notebooks on", name, flush=True)
    with (
        (out / "driver-timing.json.gz").open("wb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as stream,
    ):
        stream.write(json.dumps(data, separators=(",", ":")).encode())
    result = summarize(data)
    (out / "timing.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    timed = sub.add_parser("benchmark")
    for k in ("assets", "baseline", "trial", "kit", "output"):
        timed.add_argument(k, type=Path)
    onepass = sub.add_parser("pass")
    for k in ("race", "player", "kit"):
        onepass.add_argument(k, type=Path)
    onepass.add_argument("role", choices=("release", "trial"))
    onepass.add_argument("output", type=Path)
    onepass.add_argument("--baseline", type=Path)
    check = sub.add_parser("check")
    check.add_argument("samples", type=Path)
    args = parser.parse_args()
    if args.mode == "benchmark":
        result = benchmark(
            *(
                getattr(args, k).resolve()
                for k in ("assets", "baseline", "trial", "kit", "output")
            )
        )
        print(result["timing"])
    elif args.mode == "pass":
        v = one(
            args.race.resolve(),
            args.player.resolve(),
            args.kit.resolve(),
            args.role,
            args.baseline.resolve() if args.baseline else None,
        )
        args.output.write_text(json.dumps(v))
    else:
        with gzip.open(args.samples, "rt") as source:
            data = json.load(source)
        assert summarize(data) == read(HERE / "timing.json")
        print("All eight roads and four paired timing samples per road checked.")
