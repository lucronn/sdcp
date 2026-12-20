"""Time a complete archive-to-60-verified-moves replay on each opening's first live player."""
import argparse
from multiprocessing import get_context
from hashlib import sha256
import json
from pathlib import Path
import platform
from runpy import run_path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
STUDY = run_path(str(HERE / "independent_replay.py"))
REPLAY = STUDY["REPLAY"]


def measure_opening(slot, role, book, kit, baseline, records):
    ids = STUDY["identities"]()
    packs = {"xz": baseline, "zstd": records / "opening-images.tar.zst"}
    game = records / (slot + ".tar.xz")
    with tarfile.open(game) as archive:
        turns = archive.extractfile("turns.jsonl")
        prefix = [json.loads(next(turns)) for _ in range(60)]
        served = json.load(archive.extractfile("served.json"))
    expected = STUDY["TRANSCRIPT"](prefix)
    assert served["notebook"] == ids[role]["candidate"] and served["agent"] == ids[role]["agent_sha256"]
    samples = {k: [] for k in packs}
    with TemporaryDirectory() as folder:
        runtime = Path(folder) / "notebook"
        REPLAY["build_runtime"](book, runtime, expected=ids[role])
        for i in range(-1, 6):
            for method in (("xz", "zstd") if i % 2 == 0 else ("zstd", "xz")):
                start = perf_counter_ns()
                with REPLAY["archived_inputs"](game, packs[method], optical_opening=True) as raw:
                    player = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                    receipt = REPLAY["replay_decisions"](player, ids[role]["candidate"], raw, kit, 240,
                                                        optical_opening=True, measure_images=True)
                    assert receipt["matching_turns"] == 60 and receipt["status"] == "matched"
                    assert receipt["controls_sha256"] == expected
                elapsed = (perf_counter_ns() - start) / 1e6
                if i >= 0:
                    samples[method].append(round(elapsed, 3))
    return dict(notebook=ids[role]["candidate"], turns=60, control_digest=expected,
                        archive_sha256=sha256(game.read_bytes()).hexdigest(),
                        jpeg_inputs=receipt["jpeg_input_turns"],
                        median_ms={k: round(median(v), 3) for k, v in samples.items()}, samples_ms=samples)


def measure(kit, installed, candidate, baseline, records):
    games = (("december-11-parent", "installed", installed), ("june-19-candidate", "new", candidate))
    result = {}
    for slot, role, book in games:
        # Each notebook imports its own jpeg_rows module and native library.
        with get_context("spawn").Pool(1) as process:
            result[slot] = process.apply(measure_opening, (slot, role, book, kit, baseline, records))
    return dict(system=platform.system(), arch=platform.machine(), runs=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("kit", "installed", "candidate", "baseline"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument("--records", type=Path, default=HERE)
    print(json.dumps(measure(**vars(parser.parse_args())), indent=2))
