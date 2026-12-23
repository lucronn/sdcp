"""Recalculate the registered comparison from each original per-picture timing."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median, quantiles

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def assess(mac, ubuntu):
    identities = read(HERE / "identity.json")
    result = {"timings": {}, "hosts": {}, "games": {}}
    for name, folder in (("mac", mac), ("ubuntu", ubuntu)):
        host = read(folder / "host.json")
        if (host["extension"], host["release"], host["decoder_source"]) != (
            identities["banded_source"], identities["original_notebook"], identities["original_decoder"]):
            raise ValueError("Registered decoder sources differ")
        result["hosts"][name] = host
        if read(folder / "boundary-cases.json")["reused_per_frame"] != [0,63,59,0]:
            raise ValueError("Boundary or quantizer check differs")
        for board in ("february", "march", "august"):
            checked = read(folder / (board + "-checked.json"))
            per_frame = checked["reused_per_frame"]
            if (checked["frames"] != len(per_frame) or checked["bands"] != 63 * len(per_frame) or
                    sum(per_frame) != checked["reused"] or checked["compared_rgb_bytes"] != 4800000 * len(per_frame)
                    or per_frame[0] != 0 or not all(0 <= count <= 63 for count in per_frame)):
                raise ValueError(f"Band totals differ for {board}")
            if name == "ubuntu" and checked != read(mac / (board + "-checked.json")):
                raise ValueError(f"The two hosts identified different reused bands on {board}")
            result["games"][board] = {k:v for k,v in checked.items() if k != "reused_per_frame"}
        data = read(folder / "february-times.json")
        pairs = data["pairs"]
        if len(pairs) != 4:
            raise ValueError("Expected four complete timing pairs")
        for i,pair in enumerate(pairs):
            order = ["full","bands"] if i % 2 == 0 else ["bands","full"]
            if list(pair) != order:
                raise ValueError("Execution order differs from registration")
            for measurement in pair.values():
                times = measurement["turn_ns"]
                if (len(times) != result["games"]["february"]["frames"] or min(times) <= 0 or
                        sum(times) != measurement["sum_ns"] or quantiles(times, n=100)[94] != measurement["p95_ns"]):
                    raise ValueError("Published aggregate differs from original clocks")
        computed = {}
        for key in ("sum_ns", "p95_ns"):
            full, bands = (median(pair[mode][key] for pair in pairs) for mode in ("full", "bands"))
            computed[key] = dict(full=full, bands=bands, saving=1 - bands / full)
        if computed != data["summary"]:
            raise ValueError("Four-pair medians differ from published times")
        result["timings"][name] = computed
    result["qualified"] = all(t["sum_ns"]["saving"] >= .10 and t["p95_ns"]["saving"] >= 0
                              for t in result["timings"].values())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mac",type=Path)
    cli.add_argument("ubuntu",type=Path)
    args = cli.parse_args()
    print(json.dumps(assess(args.mac, args.ubuntu), indent=2, allow_nan=False))
