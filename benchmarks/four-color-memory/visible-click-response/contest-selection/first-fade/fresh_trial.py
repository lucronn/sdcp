"""Play and independently score two unmodified games and a one-picture camera delay."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
from fresh import cache, labels, read, registered_case, MEMORY
sys.path.insert(0, str(MEMORY))
from stage import stage

ORDER = {"delayed-easy": ("before","after"), "hard": ("after","before"), "easy": ("before","after")}


def score(root):
    titles = labels() | read(HERE.parents[1] / "headings.json") | read(HERE.parents[2] / "four-sampled-colors/headings.json")
    pins = {"before": read(HERE.parent / "release.json"), "after": read(HERE / "candidate.json")}
    cases = {}
    for case, roles in ORDER.items():
        mode = "hard" if case == "hard" else "easy"
        pair = {}
        for role in roles:
            folder = root / (case + "-" + role)
            result = registered_case(folder, mode, role, titles, pins)
            practice = read(folder / "practice.json")
            pair[role] = {"rounds": result["completed"], "decisions": result["decisions"], "pictures": result["frames"],
                          "errors": [practice[k] for k in ("refused","dropped","agent_errors")], "evidence": result}
            if case == "delayed-easy":
                pair[role]["delay"] = read(folder / "delay.json")
        assert len({(p["evidence"]["seed"],p["evidence"]["opening"]) for p in pair.values()}) == 1
        cases[case] = pair
    complete = all(r["decisions"] == 149 and r["pictures"] == 596 and not any(r["errors"]) and r["rounds"] is not None
                   for pair in cases.values() for r in pair.values())
    normal = complete and all(cases[k]["after"]["rounds"] >= max(3, cases[k]["before"]["rounds"]) for k in ("easy","hard"))
    delayed = cases["delayed-easy"]
    recovery = (complete and delayed["before"]["rounds"] == 0 and delayed["after"]["rounds"] >= 3
                and len(delayed["before"]["evidence"]["actions"]) == 1)
    out = {"cases": cases, "complete": complete, "normal_passed": normal, "live_recovery": recovery}
    (root / "fresh.json").write_text(json.dumps(out,indent=2) + "\n")
    return out


def run(root, kit, before, after, offline=None):
    root.mkdir(parents=True)
    packages = {"before": before, "after": after}
    for role, pin in (("before", HERE.parent / "release.json"), ("after", HERE / "candidate.json")):
        assert sha256((packages[role] / "sdcp-contest.ipynb").read_bytes()).hexdigest() == read(pin)["notebook"]
    if offline is None:
        offline = root / "offline"
        cache(offline)
    for mode in ("easy", "hard"):
        stage(mode, kit, root / ("kit-" + mode), offline, viewport=[1512, 982])
    for case, roles in ORDER.items():
        mode = "hard" if case == "hard" else "easy"
        for role in roles:
            pack = packages[role]
            source = pack / ("installed" if (pack / "installed").is_dir() else "source")
            target = root / (case + "-" + role)
            args = [source, root / ("kit-" + mode), pack / "sdcp-contest.ipynb", target]
            if case == "delayed-easy":
                command = [HERE / "delay_frame.py", *args]
            else:
                command = [BENCH / "unfamiliar-paddle/play.py", *args, "memory", "--minutes", ".5",
                           "--day","2029-03-17","--seed-salt","first-fading-control"]
            with target.with_suffix(".log").open("w") as log:
                subprocess.run([sys.executable, *command], stdout=log, stderr=subprocess.STDOUT, check=True)
            print(target.name, flush=True)
    out = score(root)
    print({name: {k: r["rounds"] for k,r in p.items()} for name,p in out["cases"].items()}, flush=True)


if __name__ == "__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:]))
