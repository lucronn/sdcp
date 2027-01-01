"""Compare the two registered Linux readers on the same photographed score crops."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


ROOT = Path(__file__).resolve().parent
SCORE = re.compile(r"\b(?:Best|Score)\s*:?\s*([0-9]{1,2})\b", re.IGNORECASE)


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def run_reader(reader, paths, env, counter):
    counter.write_text("")
    start = perf_counter()
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / reader), *map(str, paths)],
        env=env, capture_output=True, check=True, timeout=120,
    )
    elapsed = perf_counter() - start
    lines = [json.loads(line) for line in result.stdout.splitlines()]
    assert [row["file"] for row in lines] == [path.name for path in paths]
    return result.stdout, len(counter.read_text().splitlines()), elapsed


def main():
    plan = json.loads((ROOT / "registration.json").read_bytes())
    readers = list(plan["sources"])
    for name, expected in plan["sources"].items():
        assert fingerprint(ROOT / name) == expected
    arms = {}
    for arm, case in plan["shots"].items():
        paths = [ROOT / row["file"] for row in case["images"]]
        assert [fingerprint(path) for path in paths] == [row["crop_sha256"] for row in case["images"]]
        arms[arm] = paths

    actual = shutil.which("tesseract")
    if actual is None:
        raise RuntimeError("Tesseract is required for the Ubuntu measurement")
    runtime = subprocess.check_output([actual, "--version"], text=True).splitlines()[:2]
    outputs, samples = {}, {reader: [] for reader in readers}
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        counter = directory / "count"
        instrument = directory / "tesseract"
        instrument.write_text("#!/bin/sh\nprintf '%s\\n' call >> \"$CROP_READER_COUNT\"\n"
                              + "exec " + shlex.quote(actual) + " \"$@\"\n")
        instrument.chmod(0o755)
        env = dict(os.environ, PATH=str(directory) + os.pathsep + os.environ["PATH"],
                   CROP_READER_COUNT=str(counter), OMP_THREAD_LIMIT="1")
        for order in (readers, readers[::-1], readers):
            for reader in order:
                calls, wall = 0, 0.0
                for arm, paths in arms.items():
                    output, n, seconds = run_reader(reader, paths, env, counter)
                    if arm in outputs and output != outputs[arm]:
                        raise ValueError(f"Ordered OCR output diverged for {arm}")
                    outputs[arm] = output
                    calls += n
                    wall += seconds
                samples[reader].append(dict(tesseract_calls=calls, wall_seconds=wall))
        # Across lanes, identical basenames can carry different pictured scores.
        mixed = [paths[-1] for paths in arms.values()]
        a, _, _ = run_reader(readers[0], mixed, env, counter)
        b, _, _ = run_reader(readers[1], mixed, env, counter)
        assert a == b and len({json.loads(line)["file"] for line in a.splitlines()}) == 1
        assert len({tuple(json.loads(line)["text"]) for line in b.splitlines()}) > 1
        blank = directory / "blank.pgm"
        blank.write_bytes(b"P5\n180 40\n255\n" + bytes([255]) * (180 * 40))
        bad = directory / "corrupt.png"
        bad.write_bytes(b"invalid picture")
        for reader in readers:
            output, _, _ = run_reader(reader, [blank], env, counter)
            assert json.loads(output) == {"file": blank.name, "text": []}
            result = subprocess.run([sys.executable, "-B", str(ROOT / reader), str(bad)],
                                    env=env, capture_output=True, timeout=30)
            assert result.returncode and not result.stdout
        visual_cases = {}
        for arm, output in outputs.items():
            decoded = [json.loads(line)["text"] for line in output.splitlines()]
            scores = [int(n) for text in decoded for n in SCORE.findall(" ".join(text))]
            assert max(scores) == plan["shots"][arm]["raw"]
            visual_cases[arm] = dict(peak=max(scores), frames=len(decoded),
                unique_crops=len({fingerprint(path) for path in arms[arm]}),
                empty_transcripts=sum(not text for text in decoded),
                transcript_sha256=sha256(output).hexdigest())
    source_calls = sum(case["frames"] for case in visual_cases.values())
    distinct_calls = sum(case["unique_crops"] for case in visual_cases.values())
    for reader, expected in zip(readers, (source_calls, distinct_calls), strict=True):
        assert all(row["tesseract_calls"] == expected for row in samples[reader])
    walls = {name: median(s["wall_seconds"] for s in rows) for name, rows in samples.items()}
    result = dict(verified_utc=datetime.now(timezone.utc).isoformat(),
                  registration_sha256=fingerprint(ROOT / "registration.json"),
                  readers=plan["sources"], platform=platform.platform(), tesseract=runtime,
                  cases=visual_cases, samples=samples, median_seconds=walls,
                  wall_time_ratio=walls[readers[0]] / walls[readers[1]],
                  identical_ordered_output=True, equal_basename_check=True,
                  blank_crop_check=True, corrupt_input_check=True)
    out = ROOT / "measurements.json"
    tmp = out.with_suffix(".pending")
    tmp.write_text(json.dumps(result, indent=2) + "\n")
    tmp.replace(out)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
