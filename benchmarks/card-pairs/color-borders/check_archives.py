"""Check the stored control streams and recompute every reported border from the original JPEGs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from measure import CARDS, PADDLE, check, game_files, read


HERE = Path(__file__).resolve().parent


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def unpack(archive, folder):
    folder.mkdir()
    with tarfile.open(archive) as bundle:
        bundle.extractall(folder, filter="data")


def images(source, run, name):
    sys.path.insert(0, str(source))
    import agent
    import card_pairs
    import paddle
    from PIL import Image

    def jpeg(key):
        picture = (run / "pictures" / (key + ".jpg")).read_bytes()
        check(sha256(picture).hexdigest() == key, "Packet image differs")
        return picture

    digest = sha256()
    count = pixels = 0
    packets = game_files(run, 299 if name in CARDS else 149)
    if name in CARDS:
        for key in sorted({p["image"] for p in packets}):
            picture = agent.game_thumbnail(jpeg(key), 480)
            outline = card_pairs.edges(picture)
            digest.update(bytes.fromhex(key))
            digest.update(outline.tobytes())
            count += 1
            pixels += outline.width * outline.height
    else:
        delivered = {p["frame"]: {p["image"], *(key for _, key in p["recent"])} for p in packets}
        for frame, key, side, witness in read(HERE / (name + "-packets.json")):
            check(key in delivered[frame] and side in ("left", "right", "top", "bottom"), "Unknown paddle input")
            gray = agent.game_thumbnail(jpeg(key), 400).convert("L")
            if side in ("left", "right"):
                gray = gray.transpose(Image.Transpose.TRANSPOSE)
            if side in ("left", "top"):
                gray = gray.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            check(sha256(gray.tobytes()).hexdigest() == witness, f"Paddle input pixels differ at frame {frame}")
            outline = paddle.court_outline(gray)
            digest.update(outline.tobytes())
            count += 1
            pixels += outline.width * outline.height
    return dict(outlines=count, pixels=pixels, outlines_sha256=digest.hexdigest())


def get_archive(row, cache, repo, fetch):
    if "repository" in row:
        file = repo / row["repository"]
    else:
        file = cache / row["file"]
        if not file.exists() and fetch:
            cache.mkdir(exist_ok=True, parents=True)
            with TemporaryDirectory(dir=cache) as tmp:
                subprocess.run(["gh", "release", "download", row["release"], "--repo", "lucronn/sdcp",
                                "--pattern", row["asset"], "--dir", tmp], check=True)
                got = Path(tmp) / row["asset"]
                check(checksum(got) == row["sha256"], "Downloaded recording differs")
                got.replace(file)
    check(file.stat().st_size == row["bytes"] and checksum(file) == row["sha256"], f"Archive differs: {file}")
    return file


def verify(repo, cache, fetch):
    identity, saved, archives = (read(HERE / n) for n in ("identity.json", "measurements.json", "archives.json"))
    check(saved["books"] == {k:identity[k] for k in ("parent", "candidate")}, "Timing notebook identity differs")
    check(set(archives) == set(saved["games"]) == set(CARDS + PADDLE), "Unexpected records")
    release = repo / "benchmarks/maze-last-return"
    check(read(release / "selection.json")["after"] == identity["parent"], "Unexpected original release")
    parent_hash = read(release / "identity.json")["practice-source.tar.gz"]["sha256"]
    results = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for role, bundle, expected in (("parent", release / "practice-source.tar.gz", parent_hash),
                                       ("candidate", HERE / "practice-source.tar.gz", identity["source"])):
            check(checksum(bundle) == expected, "Source archive differs")
            src = root / role
            unpack(bundle, src)
            notebook = root / (role + ".ipynb")
            subprocess.run([sys.executable, "build_submission.py", str(notebook)], cwd=src, check=True)
            check(checksum(notebook) == identity[role], "Rebuilt notebook differs")
        for name, record in saved["games"].items():
            folder = root / name
            unpack(get_archive(archives[name], cache, repo, fetch), folder)
            stream = folder / "turns.jsonl"
            check(checksum(stream) == record["turns_file_sha256"], "Turn stream differs")
            rows = [json.loads(line) for line in stream.read_bytes().splitlines()]
            controls = sha256()
            for r in rows:
                controls.update(json.dumps([r["frame"], r["tool"], r["params"]], sort_keys=True, separators=(",", ":")).encode() + b"\n")
            check(controls.hexdigest() == record["controls_sha256"] and len(rows) == record["turns"], "Control receipts differ")
            for role in ("parent", "candidate"):
                command = [sys.executable, str(Path(__file__).resolve()), "--images", str(root/role), str(folder), name]
                measurement = json.loads(subprocess.check_output(command))
                check(all(record[key] == value for key, value in measurement.items()), f"Border bytes differ in {role} on {name}")
            entry = {k:record[k] for k in ("turns", "outlines", "pixels")}
            if name in CARDS[:3]:
                pairs = record["paired_cpu_ms"]
                check(len(pairs) == 5 and all(min(p.values()) > 0 for p in pairs), "Invalid paired times")
                saving = median(1-p["candidate"]/p["parent"] for p in pairs)
                check(saving == record["median_paired_saving"], "Timing statistic differs")
                entry["median_saving_percent"] = round(100 * saving, 2)
                entry["slower_pairs"] = sum(p["candidate"] > p["parent"] for p in pairs)
            results[name] = entry
    passed = all(saved["games"][k]["median_paired_saving"] >= .1 for k in CARDS[:3])
    check(passed == saved["timings_passed"], "Timing verdict differs")
    return dict(games=results, total_turns=sum(v["turns"] for v in results.values()),
                total_pixels=sum(v["pixels"] for v in results.values()), timings_passed=passed)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--images"]:
        result = images(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--repository", type=Path, default=HERE.parents[2])
        parser.add_argument("--archives", type=Path, required=True)
        parser.add_argument("--fetch", action="store_true")
        args = parser.parse_args()
        result = verify(args.repository.resolve(), args.archives.resolve(), args.fetch)
    print(json.dumps(result, indent=2))
