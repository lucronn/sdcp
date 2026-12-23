"""Recompute the preregistered medians from all per-decision CPU samples."""
from argparse import ArgumentParser
import json
from math import ceil
from pathlib import Path
from statistics import median


def check(data, control_digest):
    batches = data["batches"]
    if len(batches) != 4:
        raise ValueError("Expected four alternating timing pairs")
    outputs = {}
    for i, pair in enumerate(batches):
        required = ("release","trial") if i % 2 == 0 else ("trial","release")
        for mode, samples in pair.items():
            if mode not in ("reader","moves") or tuple(samples) != required:
                raise ValueError("Unexpected timing mode or run order")
            for role, measured in samples.items():
                turns = measured["turn_ns"]
                if not (len(turns) == measured["decisions"] == 599 and all(type(t) is int and t > 0 for t in turns)
                        and sum(turns) == measured["cpu_ns"]
                        and sorted(turns)[ceil(.95*599)-1] == measured["p95_cpu_ns"]):
                    raise ValueError(f"Some turn times are missing for {role}, {mode}, pair {i+1}")
                outputs.setdefault(mode,set()).add(measured["values_sha256"])
    if len(outputs["reader"]) != 1 or outputs["moves"] != {control_digest}:
        raise ValueError("The measured process did not reproduce the recorded controls or the same scores")
    scores = {}
    for mode, metric in (("reader","cpu_ns"),("moves","cpu_ns"),("moves","p95_cpu_ns")):
        old,new = [median(pair[mode][role][metric] for pair in batches) for role in ("release","trial")]
        scores[mode+"_"+metric] = dict(release=old,trial=new,saving=1-new/old)
    passed = (scores["reader_cpu_ns"]["saving"] >= .30 and scores["moves_cpu_ns"]["saving"] >= .04
              and scores["moves_p95_cpu_ns"]["saving"] >= -.05)
    if scores != data["summary"] or passed != data["timing_passed"]:
        raise ValueError("Summary differs from the registered time measurements")
    return dict(summary=scores, timing_passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("timing",type=Path)
    cli.add_argument("fidelity",type=Path)
    args=cli.parse_args()
    fidelity=json.loads(args.fidelity.read_bytes())
    if "fidelity" in fidelity:
        fidelity=fidelity["fidelity"]
    print(json.dumps(check(json.loads(args.timing.read_bytes()),fidelity["february"]["controls"]["values_sha256"]),indent=2))
