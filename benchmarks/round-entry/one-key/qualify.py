"""Check the installed notebook, fresh build, earlier tests and the private Kaggle return."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from panel import digest, read
from registry import RELEASES, save


def qualify(benchmarks, root):
    study = benchmarks / "round-entry"
    previous = study / "board-openings"
    assert digest(previous / "build.json") == "1cc3b4bc9b71a718c41cb79372c465a041e354ec43b480b9b3a3e7a3041b51b3"
    assert digest(root / "build.json") == "66a39a4f25fb24b37e191ac29a570cc35ccf86e07ebc3bd168d3fbed83fb1cea"
    build = read(root / "build.json")
    prior = read(previous / "build.json")
    assert build["notebook"] == RELEASES["r28"]
    assert build["previous"] == prior["notebook"] == RELEASES["r27"]
    assert build["patches"] == prior["patches"] | {"timing.patch": digest(HERE / "timing.patch")}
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
    assert total == 707
    timing = read(root / "timing-tests.json")
    assert timing["passed"] and timing["tests"] == 11 and timing["modules"] == {"agent.py": files["agent.py"]}
    checks.update(previous_focused=total, one_key=timing["tests"])
    return dict(notebook=build["notebook"], agent=files["agent.py"], checks=checks)


def hosted(root, result):
    release = read(root / "build.json")
    remote = read(result / "hosted.json")
    replay = read(result / "retention.json")
    assert remote["release_notebook"] == release["notebook"] == RELEASES["r28"]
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
    report = qualify(args.benchmarks, args.root)
    if args.returned:
        report["kaggle"] = hosted(args.root, args.returned)
    save(args.output, report)
    print(report)
