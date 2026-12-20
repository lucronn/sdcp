"""Store the distinct original JPEGs needed before the maze's first usable board reading."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import lzma
from pathlib import Path
import platform
from runpy import run_path
from statistics import median
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parents[1] / "qualification/partial-readings/replay.py"
SLOTS = ("december-11-parent", "june-19-candidate", "december-11-candidate", "june-19-parent")


def required(stream, has_scene):
    for frame in range(4, 241, 4):
        row = json.loads(next(stream))
        if row["frame"] != frame:
            raise ValueError(f"Missing opening frame {frame}")
        if not has_scene(row):
            yield frame, row["image_sha256"], row["image_bytes"]


def collect(work, slots):
    has_scene = run_path(str(REPLAY))["has_recorded_scene"]
    images = {}
    for slot in slots:
        run = work / slot
        with (run / "turns.jsonl").open() as ledger:
            for frame, digest, length in required(ledger, has_scene):
                jpeg = (run / "opening" / f"{frame:05}.jpg").read_bytes()
                if len(jpeg) != length or sha256(jpeg).hexdigest() != digest:
                    raise ValueError(f"Opening image disagrees with {slot} at {frame}")
                images.setdefault(digest, jpeg)
    return images


def tar_bytes(images, names):
    sink = BytesIO()
    with tarfile.open(fileobj=sink, mode="w") as archive:
        for name in names:
            info = tarfile.TarInfo(name + ".jpg")
            info.size = len(images[name])
            archive.addfile(info, BytesIO(images[name]))
    return sink.getvalue()


def pack(work, output, baseline, manifest, slots):
    images = collect(work, slots)
    payload = tar_bytes(images, images)
    compressed = subprocess.run(["zstd", "-q", "-15", "--long=24", "-T1", "-c"], input=payload,
                                stdout=subprocess.PIPE, check=True).stdout
    output.write_bytes(compressed)
    baseline.write_bytes(lzma.compress(tar_bytes(images, sorted(images)), preset=3))
    manifest.write_text(json.dumps({name: len(data) for name, data in images.items()}, indent=2) + "\n")


def read_images(path, expected):
    if path.suffix == ".zst":
        data = subprocess.run(["zstd", "-qdc", "--", str(path.resolve(strict=True))], stdout=subprocess.PIPE, check=True).stdout
        source = tarfile.open(fileobj=BytesIO(data), mode="r:")
    else:
        source = tarfile.open(path, mode="r|xz")
    images = {}
    with source as archive:
        for member in archive:
            digest = member.name.removesuffix(".jpg")
            if not member.isfile() or member.name != digest + ".jpg" or member.size != expected.get(digest) or digest in images:
                raise ValueError("Unexpected, duplicate or incorrectly sized opening image")
            jpeg = archive.extractfile(member).read()
            if sha256(jpeg).hexdigest() != digest:
                raise ValueError("Opening image digest mismatch")
            images[digest] = jpeg
    if images.keys() != expected.keys():
        raise ValueError("Missing original opening image")
    return images


def measure(baseline, packed, manifest):
    expected = json.loads(manifest.read_bytes())
    paths = {"xz": baseline, "zstd": packed}
    assert read_images(baseline, expected) == read_images(packed, expected)
    times = {k: [] for k in paths}
    for i in range(8):
        for key in (("xz", "zstd") if i % 2 == 0 else ("zstd", "xz")):
            start = perf_counter_ns()
            read_images(paths[key], expected)
            times[key].append(perf_counter_ns() - start)
    reports = {k: dict(bytes=p.stat().st_size, sha256=sha256(p.read_bytes()).hexdigest(),
                       median_ms=round(median(times[k]) / 1e6, 3),
                       samples_ms=[round(v / 1e6, 3) for v in times[k]]) for k, p in paths.items()}
    return dict(system=platform.system(), arch=platform.machine(), images=len(expected),
                jpeg_bytes=sum(expected.values()), manifest_sha256=sha256(manifest.read_bytes()).hexdigest(),
                zstd_version=subprocess.check_output(["zstd", "--version"], text=True).strip(),
                encodings=reports)


def audit(records=HERE):
    replay = run_path(str(REPLAY))
    expected = {}
    per_game = {}
    for slot in SLOTS:
        with tarfile.open(records / (slot + ".tar.xz"), "r|xz") as archive:
            for member in archive:
                if member.name == "turns.jsonl":
                    rows = list(required(archive.extractfile(member), replay["has_recorded_scene"]))
                    break
            else:
                raise ValueError("Missing turn ledger")
        per_game[slot] = len(rows)
        for frame, digest, length in rows:
            if expected.setdefault(digest, length) != length:
                raise ValueError(f"Conflicting sizes at {slot} frame {frame}")
    packed = records / "opening-images.tar.zst"
    images = read_images(packed, expected)
    manifest_sha = sha256((json.dumps(expected, indent=2) + "\n").encode()).hexdigest()
    reports = {}
    with TemporaryDirectory() as temp:
        baseline = Path(temp) / "baseline.tar.xz"
        baseline.write_bytes(lzma.compress(tar_bytes(images, sorted(images)), preset=3))
        assert read_images(baseline, expected) == images
        for host in ("mac", "linux"):
            sample = json.loads((records / f"{host}-opening-times.json").read_bytes())
            assert (sample["system"], sample["arch"]) == {"mac": ("Darwin", "arm64"), "linux": ("Linux", "x86_64")}[host]
            assert sample["images"] == len(expected) and sample["jpeg_bytes"] == sum(expected.values())
            assert sample["manifest_sha256"] == manifest_sha
            for key, path in (("xz", baseline), ("zstd", packed)):
                timing = sample["encodings"][key]
                assert timing["bytes"] == path.stat().st_size and timing["sha256"] == sha256(path.read_bytes()).hexdigest()
                assert len(timing["samples_ms"]) == 8 and abs(timing["median_ms"] - median(timing["samples_ms"])) <= .002
            a, b = (sample["encodings"][key] for key in ("xz", "zstd"))
            assert b["bytes"] <= .7 * a["bytes"] or (b["bytes"] <= a["bytes"] and b["median_ms"] <= .5 * a["median_ms"])
            reports[host] = {k: sample["encodings"][k]["median_ms"] for k in ("xz", "zstd")}
        return dict(required_frames=per_game, distinct_images=len(images), jpeg_bytes=sum(expected.values()),
                    baseline_bytes=baseline.stat().st_size, packed_bytes=packed.stat().st_size, median_ms=reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    make = modes.add_parser("pack")
    for name in ("work", "output", "baseline", "manifest"):
        make.add_argument(name, type=Path)
    make.add_argument("--slots", choices=SLOTS, nargs="+", default=SLOTS)
    speed = modes.add_parser("measure")
    for name in ("baseline", "packed", "manifest"):
        speed.add_argument(name, type=Path)
    check = modes.add_parser("audit")
    check.add_argument("--records", type=Path, default=HERE)
    args = vars(parser.parse_args())
    mode = args.pop("mode")
    if mode == "pack":
        pack(**args)
    else:
        print(json.dumps((measure if mode == "measure" else audit)(**args), indent=2))
