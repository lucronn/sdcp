"""Select only after both hosts' archived comparisons and full test logs pass."""
import argparse
import json
from pathlib import Path
import re
from runpy import run_path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def qualify(input_folder, acknowledged=False):
    ids = read(input_folder / "identity.json")
    checks = {}
    hosts = {}
    for host in ("mac", "linux"):
        scores = read(input_folder / (host + ".json"))
        assert scores["host"] == host and (scores["candidate"], scores["baseline"]) == (ids["candidate"], ids["parent"])
        log = (input_folder / (host + "-tests.log")).read_text()
        count = re.search(r"^Ran (\d+) tests in [\d.]+s$", log, re.M)
        assert count and log.rstrip().endswith("\nOK")
        checks[host + "_courts_and_stock"] = scores["passed"]
        checks[host + "_full_suite"] = int(count[1]) == 373
        if acknowledged:
            evidence = read(input_folder / ("result.json" if host == "mac" else "linux-result.json"))
            assert (evidence["host"], evidence["parent"], evidence["candidate"]) == (host, ids["parent"], ids["candidate"])
            checks[host + "_confirmed_duplicates"] = evidence["passed"] and all(evidence["checks"].values())
        hosts[host] = {"tests":int(count[1]), "all_game_turns":[596, sum(row["turns"] for row in scores["stock"].values())]}
    if acknowledged:
        cases = read(input_folder / "receipt-cases.json")["cases"]
        retry = ("missing receipt", "rejected move", "dropped move", "interrupted move",
                 "different held pointer", "next observation after skip")
        checks["receipt_counterexamples"] = (cases.get("acknowledged destination") == "skip"
                                             and all(cases.get(name) == "move" for name in retry))
    return dict(candidate=ids["candidate"], parent=ids["parent"], criteria=checks, hosts=hosts,
                selection_supported=all(checks.values()))


def install(args):
    register = run_path(str(args.selector))["register"]
    return register(args.project, args.notebook, args.source, args.circuit, args.proof, args.host,
                    args.mode == "preview", identity_file="release-identity.json", stage_file="release-identity.json",
                    module="paddle.py", receipt_prefix="pointer-paddle")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    verify = modes.add_parser("qualify")
    verify.add_argument("folder", type=Path)
    verify.add_argument("--acknowledged", action="store_true")
    for mode in ("preview", "install"):
        select = modes.add_parser(mode)
        select.add_argument("host", choices=("mac", "linux"))
        for name in ("project", "notebook", "source", "circuit", "proof", "selector"):
            select.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.folder, args.acknowledged) if args.mode == "qualify" else install(args), indent=2))
