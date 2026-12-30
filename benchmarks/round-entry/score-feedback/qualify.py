"""Check the installed notebook, fresh build, earlier tests and the private Kaggle return."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
CANDIDATE = "8edbdfc3343dc2ade77e1a91498a643da58dac0a36c4df555c694dd87c686170"
BUILD = "2e4b602dc0660fffda9259082ad625b2eaa41456dece28e3f8c178985ab6f1aa"


def qualify(benchmarks, root):
    from panel import digest, read
    from registry import RELEASES

    study = benchmarks / "round-entry"
    previous = study / "one-key"
    assert digest(previous / "build.json") == "66a39a4f25fb24b37e191ac29a570cc35ccf86e07ebc3bd168d3fbed83fb1cea"
    assert digest(root / "build.json") == BUILD
    build = read(root / "build.json")
    prior = read(previous / "build.json")
    assert build["notebook"] == CANDIDATE
    assert build["previous"] == prior["notebook"] == RELEASES["r28"]
    assert build["patches"] == prior["patches"] | {"feedback.patch": digest(HERE / "feedback.patch")}
    files = build["files"]
    assert len(files) == 34 and files.keys() == prior["files"].keys()
    assert {k for k, v in files.items() if prior["files"][k] != v} == {"agent.py"}
    assert read(root / "restore.json") == dict(notebook=build["notebook"], clean=34, overwritten=34, packed=22)
    assert not read(root / "imports.json")["errors"]
    wire = read(root / "serialization.json")
    assert wire["cells"] == 36 and wire["is_private"]
    assert not any(wire["enable_" + k] for k in ("gpu", "tpu", "internet"))
    checks = run_path(str(study / "qualification.py"))["checks"](root, build)
    total = checks.pop("new")
    checks.pop("road")  # Included in the set of earlier focused tests.
    for check in sorted(previous.glob("*-tests.json")):
        result = read(root / check.name)
        assert result["tests"] == read(check)["tests"] and result.get("passed", result.get("successful"))
        assert result["modules"] and all(pin == files[k] for k, pin in result["modules"].items())
        total += result["tests"]
    assert total == 718
    feedback = read(root / "feedback-tests.json")
    assert feedback["passed"] and feedback["tests"] == 15
    assert feedback["modules"] == {"agent.py": files["agent.py"]}
    checks.update(previous_focused=total, feedback=feedback["tests"])
    return dict(notebook=build["notebook"], agent=files["agent.py"], checks=checks)


def hosted(root, result):
    from panel import read

    release = read(root / "build.json")
    remote = read(result / "hosted.json")
    replay = read(result / "retention.json")
    assert remote["release_notebook"] == release["notebook"] == CANDIDATE
    assert remote["status"] == "COMPLETE" and remote["version"] >= 1
    assert remote["is_private"] and not any(remote["enable_" + k] for k in ("internet", "gpu", "tpu"))
    assert remote["competition_sources"] == ["generalist-gaming-agent"]
    assert remote["source_cells"] == 36 and len(remote["compiled_helpers_in_output"]) == 8
    assert remote["output"]["rows"] == [{"game_id": "placeholder", "score": 0.0}]
    assert read(result / "files.json") == release["files"]
    assert replay["reference"] == read(root / "retention.json")["reference"]
    assert replay["notebook"] == remote["returned_sha256"] and replay["passed"]
    assert replay["matching_actions"] == replay["verified_requests"] == 447 and not replay["mismatches"]
    return dict(download=remote["returned_sha256"], modules=len(release["files"]),
                helpers=len(remote["compiled_helpers_in_output"]), puzzle_moves=replay["matching_actions"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "root", "output"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    parser.add_argument("--returned", type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args = parser.parse_args()
    sys.path.insert(0, str(args.benchmarks / "round-entry/one-key"))
    from registry import save

    report = qualify(args.benchmarks, args.root)
    if args.returned:
        report["kaggle"] = hosted(args.root, args.returned)
    save(args.output, report)
    print(report)
