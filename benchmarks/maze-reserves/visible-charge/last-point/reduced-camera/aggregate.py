"""Recompute archive fidelity and CPU comparisons from the published per-decision records."""
import argparse
import json
from pathlib import Path
import statistics

from measure import compare, read


def collect(archives):
    reports = {}
    for host in ("mac", "ubuntu"):
        reports[host] = {}
        for case in ("nov12", "nov16", "nov17"):
            parent = archives / f"{host}-{case}"
            folder = parent / "evidence" if (parent / "evidence").exists() else parent
            result = read(folder / "result.json")
            report = {}
            for role, summary in result["summary"].items():
                totals, tails = [], []
                for i, block in enumerate(result["rounds"], 1):
                    round_dir = folder / f"round-{i}"
                    times = read(round_dir / role / "times.json")
                    totals.append(sum(times) / 1e6)
                    tails.append(statistics.quantiles(times,n=100,method="inclusive")[94] / 1e6)
                    if role != "release":
                        actual = compare(round_dir / "release", round_dir / role)
                        if actual != block["pairs"][role]:
                            raise ValueError(f"Decision records differ: {host}/{case}/{role}")
                if statistics.median(totals) != summary["total_ms"] or statistics.median(tails) != summary["p95_ms"]:
                    raise ValueError(f"Timing records differ: {host}/{case}/{role}")
                report[role] = summary
            if not result["fidelity_passed"] or (case == "nov12" and not result["timing_passed"]):
                raise ValueError(f"Qualification gate failed: {host}/{case}")
            reports[host][case] = dict(rounds=len(result["rounds"]), inputs=result["inputs"], host=result["host"],
                                       summaries=report)
    return reports


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.write_text(json.dumps(collect(args.archives), indent=2)+"\n")
