"""Compare exact pictured borders, complete controls and CPU on the six original games."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory


CARDS = ("deck-known-final", "deck-fresh-final", "smaller-candidate", "previous-fresh")
PADDLE = ("A-trial", "D-trial")


def read(path):
    return json.loads(path.read_bytes())


def check(condition, message):
    if not condition:
        raise ValueError(message)


def game_files(run, expected):
    rows = [json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()]
    pictures = read(run / "pictures.json")
    check([r["frame"] for r in rows] == list(range(4, 4*(expected+1), 4)), f"Missing clock points in {run}")
    check([(r["frame"], r["image_sha256"]) for r in rows] == [(p["frame"], p["image"]) for p in pictures],
          f"Decision pictures differ in {run}")
    return pictures


def worker(kind, repo, run, sdk, module):
    earlier = runpy.run_path(str(repo / "benchmarks/card-pairs/picture-reuse/measure.py"))
    sys.path[:0] = [str(module), str(sdk)]
    import agent
    import card_pairs
    import paddle

    if kind == "time":
        return earlier["one_game"](run, sdk, module)
    hash_out = sha256()
    count = 0
    pixels = 0
    if kind == "card":
        for key in sorted({p["image"] for p in game_files(run, 299)}):
            raw = (run / "pictures" / (key + ".jpg")).read_bytes()
            check(sha256(raw).hexdigest() == key, "JPEG digest differs")
            picture = agent.game_thumbnail(raw, 480)
            outline = card_pairs.edges(picture)
            check(outline.mode == "L" and outline.size == picture.size, "Unexpected card outline")
            hash_out.update(bytes.fromhex(key))
            hash_out.update(outline.tobytes())
            count += 1
            pixels += picture.width * picture.height
    else:
        game_files(run, 149)
        original = paddle.court_outline
        def examined(picture):
            nonlocal count, pixels
            outline = original(picture)
            check(outline.mode == "L" and outline.size == picture.size, "Unexpected paddle outline")
            hash_out.update(outline.tobytes())
            count += 1
            pixels += picture.width * picture.height
            return outline
        paddle.court_outline = examined
        acted = earlier["one_game"](run, sdk, module)
        check(acted["frames"] == 149 and count, "Incomplete paddle record")
        return dict(outlines=count, pixels=pixels, outlines_sha256=hash_out.hexdigest(),
                    turns=acted["frames"], controls_sha256=acted["actions_sha256"])
    return dict(outlines=count, pixels=pixels, outlines_sha256=hash_out.hexdigest())


def measure(args):
    previous = runpy.run_path(str(args.repository / "benchmarks/card-pairs/picture-reuse/measure.py"))
    identity = read(args.identity)
    books = {"parent": identity["parent"], "candidate": identity["candidate"]}
    result = dict(books=books, host=platform.platform(), python=platform.python_version(), games={})
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for role, checksum in books.items():
            previous["materialize"](getattr(args, role), checksum, root / role)
        def work(kind, role, run):
            command = [sys.executable, __file__, "--worker", kind, str(args.repository), str(run),
                       str(args.sdk), str(root / role)]
            return json.loads(subprocess.check_output(command, cwd=root))
        for name in CARDS + PADDLE:
            folder = args.runs / name
            kind = "card" if name in CARDS else "paddle"
            before, after = (work(kind, role, folder) for role in books)
            check(before == after, f"Original and trial outlines or controls differ in {name}")
            summary = dict(**before, turns_file_sha256=sha256((folder / "turns.jsonl").read_bytes()).hexdigest())
            if kind == "card":
                timed = name in CARDS[:3]
                pairs, controls = [], set()
                for i in range(5 if timed else 1):
                    pair = {}
                    for role in (list(books) if i % 2 == 0 else list(reversed(books))):
                        report = work("time", role, folder)
                        check(report["frames"] == 299, f"Incomplete {role} replay in {name}")
                        controls.add(report["actions_sha256"])
                        pair[role] = report["cpu_ms"]
                    pairs.append(pair)
                check(len(controls) == 1, f"Control difference in {name}")
                summary.update(turns=299, controls_sha256=controls.pop())
                if timed:
                    summary.update(paired_cpu_ms=pairs,
                                   median_paired_saving=median(1-p["candidate"]/p["parent"] for p in pairs))
            result["games"][name] = summary
            print(name, "verified", file=sys.stderr, flush=True)
    result["timings_passed"] = all(result["games"][name]["median_paired_saving"] >= .10 for name in CARDS[:3])
    return result


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        result = worker(sys.argv[2], *(Path(arg).resolve() for arg in sys.argv[3:]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("repository", "runs", "sdk", "parent", "candidate", "identity"):
            parser.add_argument("--" + name, type=lambda arg: Path(arg).resolve(), required=True)
        result = measure(parser.parse_args())
    print(json.dumps(result, indent=2, allow_nan=False))
