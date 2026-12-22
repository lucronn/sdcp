"""Rebuild the driver, verify the three archived races and optionally repeat the December race."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from urllib.request import urlopen

import polars as pl

from capture import BENCHMARKS, HERE, stage
from recover import recover


ARCHIVE = "two-racing-scoreboards.tar.gz"
ASSET = "https://github.com/lucronn/sdcp/releases/download/linux-racing-scoreboard/" + ARCHIVE
ARCHIVE_SHA = "90ab90121c79918833174e48708925a0d7d6329c8c693dccc015d3f3e42fda2d"
DIGITS_SHA = "f558a86474b41441c13bbfef30b5e97ebbe6a859b47d8015f27b7416e7c525b9"
PRACTICE_SHA = "4d001a9d77f82846725143f9bf8c1b31770c2301844363d2548fc1820d362e3c"


def data(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def execute(*args, cwd=None, env=None):
    subprocess.run([sys.executable, *args], cwd=cwd, env=env, check=True)


def verified_download(url, expected):
    with urlopen(url, timeout=90) as response:
        blob = response.read()
    if sha256(blob).hexdigest() != expected:
        raise ValueError(f"Public download mismatch: {url}")
    return blob


def check_repeat(repeat, reference, result, notebook):
    original = lines(reference / "turns.jsonl")
    turns = lines(repeat / "turns.jsonl")
    scores = data(HERE / "december.json")["scores"]
    for a, b, truth in zip(original, turns, scores, strict=True):
        assert all(a[k] == b[k] for k in ("frame", "tool", "params", "image_sha256", "race_screen"))
        if a["race_screen"] == "racing":
            assert b["race_score"] == truth
    assert len(turns) == 149
    rec = data(repeat / "practice.json")
    assert rec["racing"] == result["scores"]["current"] and rec["game_s"] == 30
    assert rec["gateway_row"] == result["parquet"] and rec["raw_score"] is None
    assert pl.read_parquet(repeat / "submission.parquet").to_dicts() == [rec["gateway_row"]]
    assert rec["notebook_sha256"] == notebook and not any(rec[k] for k in ("agent_errors", "refused", "dropped"))
    episode, = data(repeat / "gga_run_details.json")["per_game_results"]
    assert episode["picture_stats"]["drawn"] == 600 and episode["cadence_stats"]["replies"] == 149
    assert episode["render_stats"]["input_timeouts"] == 0 and episode["status"] == "ok"
    assert turns[-1]["image_sha256"] == sha256((repeat / "race-peak.jpg").read_bytes()).hexdigest()


def verify(root, live):
    pins = data(BENCHMARKS / "thrust-flight/control-table/protocol.json")
    stage(root, notebook_release={"release": "visible-gate-approach", "notebook": pins["released"], "source": pins["source"]})
    source = root / "source"
    kit = root / "kit"
    organizer_env = {**os.environ, "PYTHONPATH": str(kit)}
    linux = root / "linux"
    (root / ARCHIVE).write_bytes(verified_download(ASSET, ARCHIVE_SHA))
    with tarfile.open(root / ARCHIVE) as archive:
        archive.extractall(linux, filter="data")
    with tarfile.open(HERE.parent / "vertical-detours/races.tar.gz") as archive:
        archive.extractall(root / "mac", members=[m for m in archive if m.name.startswith("released/")], filter="data")
    candidate = root / "derived.py"
    execute(HERE / "digit_samples.py", linux / "july", source, candidate)
    subprocess.run(["patch", "-p1", "-i", HERE / "linux-score-digits.patch"], cwd=source, check=True)
    assert candidate.read_bytes() == (source / "race_digits.py").read_bytes()
    assert sha256(candidate.read_bytes()).hexdigest() == DIGITS_SHA
    shutil.copyfile(HERE / "test_linux_hud.py", source / "tests/test_linux_hud.py")
    shutil.copyfile(HERE / "fixtures/linux-racing-hud.png", source / "tests/fixtures/linux-racing-hud.png")
    with tarfile.open(fileobj=BytesIO(verified_download(ASSET.rsplit("/", 1)[0] + "/practice-source.tar.gz", PRACTICE_SHA))) as archive:
        for member in archive:
            assert member.isfile() and archive.extractfile(member).read() == (source / member.name).read_bytes()
    book = root / "sdcp-contest.ipynb"
    execute("build_submission.py", root / "updated.ipynb", cwd=source)
    assert (root / "updated.ipynb").read_bytes() == book.read_bytes()
    helpers, = [c for c in data(book)["cells"] if c["id"] == "native-helpers"]
    execute("-c", "".join(helpers["source"]) + "\nassert all(results.values())", cwd=source)
    with (root / "package-tests.txt").open("w") as output:
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=source,
                       stdout=output, stderr=subprocess.STDOUT, env=organizer_env, check=True)
    test_log = (root / "package-tests.txt").read_text()
    assert "skipped" not in test_log and test_log.rstrip().endswith("OK")
    print(next(line for line in test_log.splitlines() if line.startswith("Ran ")), flush=True)
    results = {}
    for name, race in (("july", linux / "july"), ("december", linux / "december"), ("mac", root / "mac/released")):
        stdout = subprocess.check_output([sys.executable, HERE / "compare.py", race, HERE / (name + ".json"), source])
        result = results[name] = json.loads(stdout)
        assert result["final_matches"] and not result["wrong"]["current"]
        if name == "mac":
            assert not result["lost_correct_frames"]
        else:
            assert result["passes_linux_gate"] and result["notebook"] == pins["released"]
        print(name, result["counts"], "finish", result["scores"]["current"]["ongoing_score"], flush=True)
    (root / "compared.json").write_text(json.dumps(results, indent=2) + "\n")
    assert results == data(HERE / "results.json")
    archive_id = data(BENCHMARKS / "thrust-flight/control-table/circuit/linux-archive.json")
    url = f"https://github.com/lucronn/sdcp/releases/download/{archive_id['tag']}/{archive_id['name']}"
    packed = root / archive_id["name"]
    packed.write_bytes(verified_download(url, archive_id["sha256"]))
    original = root / "original"
    original.mkdir()
    subprocess.run(["tar", "-xf", packed, "-C", original], check=True)
    earlier = data(HERE / "original-scores.json")
    for slot in ("clocked-release", "clocked-trial"):
        assert recover(linux / "july", original / slot, HERE / "july.json") == earlier[slot]
    a, b = (data(linux / name / "pictures.json") for name in ("july", "december"))
    assert earlier["between_courses"] == dict(distinct_frames=sum(x["image"] != y["image"] for x, y in zip(a, b, strict=True)), compared=len(a))
    print("Recovered all 149 decision pictures from each earlier Linux circuit, including the final 169.", flush=True)
    saved = root / "archived-repeat"
    with tarfile.open(HERE / "repeat.tar.gz") as archive:
        archive.extractall(saved, filter="data")
    assert data(saved / "compared.json") == results
    check_repeat(saved / "repeat", linux / "december", results["december"], pins["released"])
    print("Verified the ordinary CLI repeat against every December picture, control and printed score.", flush=True)
    if live:
        repeat = root / "repeat"
        execute("practice_notebook.py", book, repeat, "--official", kit, "--games", "off_line",
                "--minutes", ".5", "--practice-date", "2026-12-22", "--practice-seed-salt", "score-read-dec22",
                "--reuse-tool-catalog", "--hash-frames", cwd=source, env=organizer_env)
        check_repeat(repeat, linux / "december", results["december"], pins["released"])
        print("Fresh normal CLI matched 149 decision photographs and controls, ending on the pictured 169.", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path, help="New directory for this verification")
    cli.add_argument("--play", action="store_true", help="Also play a fresh December race with the normal CLI")
    args = cli.parse_args()
    verify(args.work.resolve(), args.play)
