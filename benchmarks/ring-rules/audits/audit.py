"""Check the frozen ring trials and report blind scores separately from later replays."""
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COMPACT = ROOT.parent / "notebook-headroom"
grade = run_path(str(ROOT / "grade.py"))
read = grade["read"]
digest = grade["digest"]
summarize = grade["summarize"]
PINS = {
    "clauses": "821cd17f7586e371c723c52d1d1e3c0630bbf5c9f5bd92dd299a7a5971a2f552",
    "routes": "7f46cc72bf67fd5399ba3cbd2f6b829c32249c68581e2abed3bd92c3aaab660f",
    "edges": "01af70638a93c6fcee1901975b9702d704b559a3aeb1cdc165b39f92abf5a3a4",
}


def check_build(folder, files, reg, base):
    for name, expected in reg["files"].items():
        assert digest((files if name == "rules.patch" else ROOT) / name) == expected
    build = read(files / "build.json")
    assert build["notebook"] == reg["trial"] and build["parent"] == base["notebook"]
    assert build["changed"] == ["ring_stack.py"] and build["patch"] == reg["files"]["rules.patch"]
    assert build["files"] == {**base["files"], "ring_stack.py": reg["player"]}
    tests = read(files / "tests.json")
    assert tests["normal_rebuild"] == tests["notebook"] == reg["trial"]
    assert tests["agent"] == build["files"]["agent.py"] and tests["reader"] == reg["player"]
    assert tests["successful"] and tests["discovered"] == tests["tests"] == 1112
    assert not any(tests[k] for k in ("skipped", "failures", "errors", "expected_failures", "unexpected_successes"))
    upload = read(folder / "serialization.json")
    assert upload["released_sha256"] == reg["trial"] and upload["released_bytes"] == build["size"]
    assert upload["cells"] == 36 and 0 < upload["upload_bytes"] <= 2**20
    assert upload["is_private"] and not any(upload["enable_" + k] for k in ("gpu", "tpu", "internet"))
    for name in ("controls.json", "objectives.json"):
        result, earlier = read(folder / name), read(ROOT / name)
        assert result["notebook"] == reg["trial"] and result["cases"] == earlier["cases"]
        assert result["total"] == earlier["total"]
    assert read(folder / "adverse.json") == {**read(ROOT / "adverse.json"), "notebook": reg["trial"]}
    return dict(tests=tests["tests"], upload_bytes=upload["upload_bytes"])


def matrix(path, prompts, reg):
    """Development controls have eight equivalents and 24 incompatible instructions."""
    report = read(path)
    assert report["notebook"] == reg["trial"] and report["reader"] == reg["player"]
    assert report["prompts"] == prompts and report["requests"] == grade["REQUESTS"]
    assert report["reference"] == {"matched": True, "decisions": 40}
    assert len(report["equivalent"]) == 8 and len(report["incompatible"]) == 24
    for row in report["equivalent"]:
        if row["matched"]:
            assert row["decisions"] == 40
        else:
            assert row["frame"] in range(4, 161, 4) and row["expected"] != row["actual"]
    for row in report["incompatible"]:
        assert row["rejected"] == (not row["selected"] and row["first_move"] == ["skip", {}])
    assert report["matches"] == sum(r["matched"] for r in report["equivalent"])
    assert report["rejected"] == sum(r["rejected"] for r in report["incompatible"])
    return dict(matches=report["matches"], rejected=report["rejected"])


def writers(folder, reg, prompts, scores):
    results = {}
    for index, writer in enumerate(("a", "b")):
        source = folder / f"writer-{writer}.json"
        assert digest(source) == reg["writers"][writer]
        start = index * 12
        assert read(source) == {k: v[start:start + 12] for k, v in prompts.items()}
        results[writer] = {}
        for role in ("parent", "revised"):
            score = scores[role]
            misses = sum(start < i <= start + 12 for i in score["misses"])
            accepts = sum(start < i <= start + 12 for i in score["false_accepts"])
            results[writer][role] = dict(matches=12 - misses, false_accepts=accepts)
    return results


def audit():
    previous = grade["grade"](ROOT, COMPACT)
    assert previous == read(ROOT / "wording.json")
    base = read(COMPACT / "build.json")
    imports = read(ROOT / "followup/imports.json")
    assert imports["errors"] == [] and imports["files"] == len(base["files"]) == 34
    sets = [ROOT / "first", ROOT / "second", ROOT / "third", ROOT]
    seen = {text for folder in sets for group in read(folder / "prompts.json").values() for text in group}
    labels = ["first", "second", "third", "fourth", "fifth", "sixth"]
    attempts = {}
    registrations = {}
    for number, (name, pin) in enumerate(PINS.items(), 5):
        folder = HERE / name
        files = ROOT / "followup" if name == "clauses" else folder
        assert digest(folder / "registration.json") == pin
        reg = registrations[name] = read(folder / "registration.json")
        assert reg["parent"] == base["notebook"] and reg["prompts"] == digest(folder / "prompts.json")
        assert reg["protocol"] == digest(ROOT / "protocol.md")
        assert reg["development"] == digest(ROOT / "development.json")
        prompts = read(folder / "prompts.json")
        assert len(prompts["equivalent"]) == len(prompts["incompatible"]) == 24
        seen.update(prompts["equivalent"] + prompts["incompatible"])
        assert len(seen) == 48 * number
        checks = check_build(folder, files, reg, base)
        checks["development"] = matrix(folder / "dev.json", reg["development"], reg)
        parent = summarize(read(folder / "parent.json"), reg["prompts"], reg["parent"], base["files"]["ring_stack.py"])
        revised = summarize(read(folder / "revised.json"), reg["prompts"], reg["trial"], reg["player"])
        passed = revised["matches"] >= 18 and revised["matches"] > parent["matches"] and not revised["false_accepts"]
        scores = dict(number=number, notebook=reg["trial"], parent=parent, revised=revised, qualified=passed)
        if name == "routes":
            scores["writers"] = writers(folder, reg, prompts, scores)
        replays = []
        for label, earlier in zip(labels, sets):
            filename = "final" if name == "clauses" and label == "fourth" else label
            replays.append(summarize(read(files / f"{filename}.json"), digest(earlier / "prompts.json"),
                                     reg["trial"], reg["player"]))
        scores["after_exposure"] = dict(per_group=24 * len(replays), matches=sum(r["matches"] for r in replays),
                                        rejected=sum(r["rejected"] for r in replays))
        scores["checks"] = checks
        attempts[name] = scores
        sets.append(folder)

    clauses, routes, edges = (registrations[name] for name in PINS)
    route_cases = digest(HERE / "routes/routes.json")
    edge_cases = digest(HERE / "edges/directions.json")
    assert route_cases == routes["route_cases"] and edge_cases == edges["edge_cases"]
    assert run_path(str(HERE / "edges/make_cases.py"))["cases"]() == read(HERE / "edges/directions.json")
    controls = dict(
        routes_before=matrix(HERE / "routes/matrix-before.json", route_cases, clauses),
        routes_after=matrix(HERE / "routes/matrix-after.json", route_cases, routes),
        routes_recheck=matrix(HERE / "edges/route-check.json", route_cases, edges),
        edges_before=matrix(HERE / "edges/baseline.json", edge_cases, routes),
        edges_after=matrix(HERE / "edges/edge-check.json", edge_cases, edges))
    all_trials = [*previous["attempts"].values(), *attempts.values()]
    return dict(parent=base["notebook"], distinct_descriptions=len(seen), attempts=attempts,
                development_controls=controls, qualified=any(t["qualified"] for t in all_trials))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    print(json.dumps(audit(), indent=2))
