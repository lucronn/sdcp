"""Audit all registrations, including candidates that missed the release threshold."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


REGISTRATIONS = {
    "first": "f14cbd4055c38985cb42f6280ad05ed537520e2b0e242456ac6562d4d9ce30ac",
    "second": "afcc833dd62f8c23c89ec29147609a3af27929fa23b425d41dfcbbd41444465d",
    "third": "89396fa47bdd5a7e87e3ea4d0b71016575fd7b5f0ea33f7e866340cfcb474420",
    "final": "8bf959ad110aa4c17a018242d28fa5e610466353623a3fc8f58131b4b8806d05",
}
PARENT = "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"
REQUESTS = "1faa6e2cf73793ed94f41e1a9978b0f79c550f02fdff76ac46c25ddc09e974bd"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def summarize(report, inputs, notebook, reader):
    assert report["prompts"] == inputs and report["requests"] == REQUESTS
    assert report["notebook"] == notebook and report["reader"] == reader
    assert report["reference"] == {"matched": True, "decisions": 40}
    assert len(report["equivalent"]) == len(report["incompatible"]) == 24
    misses, accepts = [], []
    for index, result in enumerate(report["equivalent"], 1):
        if result["matched"]:
            assert result["decisions"] == 40
        else:
            assert result["frame"] in range(4, 161, 4) and result["actual"] != result["expected"]
            misses.append(index)
    for index, result in enumerate(report["incompatible"], 1):
        rejected = not result["selected"] and result["first_move"] == ["skip", {}]
        assert result["rejected"] == rejected
        if not rejected:
            accepts.append(index)
    assert report["matches"] == 24 - len(misses) and report["rejected"] == 24 - len(accepts)
    return dict(matches=report["matches"], misses=misses, rejected=report["rejected"], false_accepts=accepts)


def grade(root, earlier):
    runs = {}
    seen = set()
    base = read(earlier / "build.json")
    assert base["notebook"] == PARENT
    final = read(root / "registration.json")
    for label, pin in REGISTRATIONS.items():
        folder = root if label == "final" else root / label
        assert digest(folder / "registration.json") == pin
        reg = read(folder / "registration.json")
        assert reg["parent"] == PARENT and reg["prompts"] == digest(folder / "prompts.json")
        assert reg["protocol"] == digest(root / "protocol.md")
        assert reg["development"] == digest(root / "development.json")
        for name, expected in reg["files"].items():
            assert digest((folder if name == "rules.patch" else root) / name) == expected
        prompts = read(folder / "prompts.json")
        assert len(prompts["equivalent"]) == len(prompts["incompatible"]) == 24
        examples = set(prompts["equivalent"] + prompts["incompatible"])
        assert len(examples) == 48 and not examples.intersection(seen)
        seen.update(examples)
        build = read(folder / "build.json")
        assert build["notebook"] == reg["trial"] and build["patch"] == reg["files"]["rules.patch"]
        assert build["files"] == {**base["files"], "ring_stack.py": reg["player"]}
        old = summarize(read(folder / "parent.json"), reg["prompts"], PARENT, base["files"]["ring_stack.py"])
        new = summarize(read(folder / "revised.json"), reg["prompts"], reg["trial"], reg["player"])
        passed = new["matches"] >= 18 and new["matches"] > old["matches"] and new["rejected"] == 24
        runs[label] = dict(parent=old, revised=new, qualified=passed)
        if label != "final":
            runs[label]["later_regression"] = summarize(
                read(folder / "final.json"), reg["prompts"], final["trial"], final["player"])

    controls = read(root / "controls.json")
    objectives = read(root / "objectives.json")
    assert controls["notebook"] == objectives["notebook"] == final["trial"]
    assert controls["cases"] == read(earlier / "controls.json")["cases"]
    original = read(earlier / "objectives.json")
    cases = objectives["cases"]
    assert cases.keys() == original["cases"].keys()
    for name, result in cases.items():
        if name != "ring":
            assert original["cases"][name] == result
    assert cases["ring"]["reference"] == original["cases"]["ring"]["reference"]
    assert cases["ring"]["requests"] == original["cases"]["ring"]["requests"] == REQUESTS
    assert original["cases"]["ring"]["successes"] == 0 and len(cases["ring"]["trials"]) == 6
    assert all(t == {"matched": True, "decisions": 40} for t in cases["ring"]["trials"])
    return dict(trial=final["trial"], thresholds=dict(minimum_equivalent=18, maximum_false_accepts=0),
                attempts=runs, distinct_descriptions=len(seen), earlier_goals=[original["total"], objectives["total"]],
                earlier_controls=controls["total"], qualified=runs["final"]["qualified"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("results", type=Path)
    cli.add_argument("earlier", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    args = cli.parse_args()
    print(json.dumps(grade(args.results, args.earlier), indent=2))
