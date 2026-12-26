"""Evaluate the registered four-pair Linux result without discarding any attempts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median

from run import CASES, read


def qualify(ubuntu, mac, stock):
    if set(ubuntu) != set(CASES) or set(mac) != {"gap-a"} or set(stock) != {"mac","ubuntu"}:
        raise ValueError("Missing registered evidence")
    first = {role: median(report["runs"][role]["opening_ms"] for report in ubuntu.values())
             for role in ("selected", "trial")}
    reduction = 100*(1-first["trial"]/first["selected"])
    checks = dict(four_native_pairs=all(r["passed"] for r in ubuntu.values()),
                  median_opening_at_least_25_percent_faster=reduction >= 25,
                  mac_gap=mac["gap-a"]["passed"],
                  mac_stock=stock["mac"]["passed"], ubuntu_stock=stock["ubuntu"]["passed"],
                  linux_save_layouts=stock["ubuntu"]["save_layouts"] == ["flat","nested"])
    return dict(native_opening_median_ms=first, percent_less_opening_time=round(reduction, 2),
                native_prepared_second_turns=sum(r["checks"]["prepared_second_turn"] for r in ubuntu.values()),
                native_prepared_full_clocks=sum(r["checks"]["prepared_full_clock"] for r in ubuntu.values()),
                checks=checks, eligible=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    a = cli.parse_args()
    stock = {host:read(a.study/(host+"-stock.json")) for host in ("mac","ubuntu")}
    print(json.dumps(qualify(read(a.study/"ubuntu.json"), read(a.study/"mac.json"), stock), indent=2))
