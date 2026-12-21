"""Send a racing recording through a saved contest notebook's organizer prediction endpoint."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import time
from urllib.request import Request, urlopen
from tempfile import TemporaryDirectory
from zipfile import ZipFile

RACING = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACING / "visible-cap"))
from race_packets import CATALOG, MARKER, restore

ORGANIZER = "4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def lines(path):
    with path.open("rb") as stream:
        yield from map(json.loads, stream)


def compare(gateway, game, output):
    from kaggle_evaluation.gga_gateway import _parse_action

    pictures = game / "pictures"
    if not pictures.is_dir():
        pictures = game.parent / "pictures"

    @lru_cache(maxsize=64)
    def read_jpeg(key):
        data = (pictures / (key + ".jpg")).read_bytes()
        if sha256(data).hexdigest() != key:
            raise ValueError(f"Recording contains a different picture for {key}")
        return data

    catalog = None
    checks = []
    with output.open("x") as trace:
        for record, original in zip(
            lines(game / "packets.jsonl"), lines(game / "turns.jsonl"), strict=True
        ):
            catalog = record.get(CATALOG, catalog)
            packet = restore(record, catalog, read_jpeg)
            assert (packet["frame"], record["image"], packet["last_action"]) == (
                original["frame"],
                original["image_sha256"],
                original["previous"],
            )
            reply = gateway.predict(gateway._observation_request(packet, catalog))
            tool, params = _parse_action(reply)
            expected = [original["tool"], original["params"]]
            actual = [tool, params]
            error = (reply.get("meta") or {}).get("error")
            item = dict(
                frame=packet["frame"],
                request=record[MARKER],
                image=record["image"],
                seconds=packet["elapsed_s"],
                remaining=packet["info"]["remaining_s"],
                program_left=packet["program_left_s"],
                history=len(packet["history"]),
                expected=expected,
                actual=actual,
                error=error,
                exact=actual == expected and error is None,
            )
            trace.write(json.dumps(item, separators=(",", ":"), allow_nan=False) + "\n")
            checks.append(item)
    if not checks:
        raise ValueError(f"No decisions in {game.name}")
    first = next((r for r in checks if not r["exact"]), None)
    info = json.loads((game / "practice.json").read_bytes())
    assert len(checks) == info["steps"]
    return dict(
        original_notebook=info["notebook_sha256"],
        seed=info["seed"],
        replies=len(checks),
        exact=sum(r["exact"] for r in checks),
        errors=sum(r["error"] is not None for r in checks),
        first_difference=first,
        countdown=[checks[0]["remaining"], checks[-1]["remaining"]],
        turns_with_active_program=sum(r["program_left"] > 0 for r in checks),
        turns_with_older_pictures=sum(r["history"] > 0 for r in checks),
        trace_sha256=digest(output),
    )


def start_and_replay(game, book, kit, sdk, launcher, work, output, book_sha):
    from kaggle_evaluation.gga_gateway import GGAGateway
    from practice_notebook import wait_for_server

    participant = work / game.name
    participant.mkdir()
    share = participant / "share"
    share.mkdir()
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("GGA_", "KAGGLE_", "PYTHONPATH"))
    }
    env.update(
        KAGGLE_IS_COMPETITION_RERUN="1",
        PYTHONPATH=str(sdk),
        GGA_ROOT=str(sdk),
        PYTHONUNBUFFERED="1",
    )
    with (output / (game.name + ".log")).open("x") as log:
        process = subprocess.Popen(
            [sys.executable, launcher / "practice_notebook.py", "--serve", book],
            cwd=participant,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
        )
        gateway = None
        try:
            port, ready = wait_for_server(process, participant)
            assert ready == book_sha
            helpers = sorted(p.name for p in participant.glob("*.so"))
            gateway = GGAGateway(competition_data_folder=kit, file_share_dir=str(share))
            (name,) = gateway.server_names
            gateway.get_client(name).close()
            gateway._attach_client(name, port)
            gateway.set_response_timeout_seconds(gateway.timeout_seconds)
            assert gateway.predict({"ping": True}) == {"ready": True}
            result = compare(gateway, game, output / (game.name + ".jsonl"))
            assert (
                gateway.predict({"ping": True}) == {"ready": True}
                and process.poll() is None
            )
            return dict(
                result,
                installed_agent_sha256=digest(participant / "agent.py"),
                helpers=helpers,
            )
        finally:
            if gateway is not None:
                gateway.get_client(gateway.server_names[0]).close()
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


SDK_INVENTORY = "db844c97e3306a7f1939e4bf52062a789e0e2e45b5c2a8d193f48e65b5cc111c"
REGISTRY = "827e7180e5d774f64913bd7ff774780e4dbacdc776366da9b70768326aa5ec42"


def prepare_sdk(destination, archive):
    benchmarks = RACING.parent
    manifest = json.loads(
        (benchmarks / "animated-number-merge/linux-release/sources.json").read_bytes()
    )
    files = manifest["sdk_files"]
    encoded = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    assert sha256(encoded).hexdigest() == SDK_INVENTORY

    def install(name, data, expected):
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Organizer file differs: {name}")
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    if archive is not None:
        if digest(archive) != ORGANIZER:
            raise ValueError("Organizer ZIP differs from the registered public kit")
        with ZipFile(archive) as bundle:
            for name, expected in {**files, "games.json": REGISTRY}.items():
                install(name, bundle.read(name), expected)
    else:
        base = (
            "https://raw.githubusercontent.com/YohanJaya/generalist-gaming-agent/"
            + manifest["sdk_commit"]
            + "/"
        )

        def fetch(item):
            name, expected = item
            for attempt in range(3):
                try:
                    with urlopen(
                        Request(
                            base + name, headers={"User-Agent": "SDCP race replay"}
                        ),
                        timeout=30,
                    ) as response:
                        data = response.read()
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(2**attempt)
            install(name, data, expected)

        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(fetch, files.items()))
        install(
            "games.json",
            (benchmarks / "submission-output/public-roster/games.json").read_bytes(),
            REGISTRY,
        )


def replay(args):
    book_sha = digest(args.notebook)
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        kit = work / "organizer"
        sdk = work / "participant-sdk"
        launcher = work / "launcher"
        launcher.mkdir()
        prepare_sdk(kit, args.kit)
        for name in ("gga", "kaggle_evaluation"):
            shutil.copytree(kit / name, sdk / name)
        with tarfile.open(args.source) as source:
            for name in ("practice_notebook.py", "practice_grid.py"):
                (launcher / name).write_bytes(source.extractfile(name).read())
        os.environ["GGA_ROOT"] = str(kit)
        sys.path[:0] = [str(kit), str(launcher)]
        root = work / "recording"
        with tarfile.open(args.archive) as archive:
            archive.extractall(root, filter="data")
        games = sorted(p.parent for p in root.glob("*/packets.jsonl"))
        if not games:
            raise ValueError("No organizer packets in the archive")
        results = {}
        for game in games:
            results[game.name] = start_and_replay(
                game, args.notebook, kit, sdk, launcher, work, out, book_sha
            )
        report = dict(
            notebook=book_sha,
            source=digest(args.source),
            organizer_sdk=SDK_INVENTORY,
            organizer_registry=REGISTRY,
            verified_zip=ORGANIZER if args.kit is not None else None,
            api=digest(sdk / "kaggle_evaluation/gga/gga_inference_server.py"),
            archive=digest(args.archive),
            os=platform.system(),
            architecture=platform.machine(),
            python=platform.python_version(),
            games=results,
        )
        (out / "relay.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({k: [v["exact"], v["replies"]] for k, v in results.items()}))
        return all(v["exact"] == v["replies"] for v in results.values())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--kit",
        type=lambda s: Path(s).resolve(),
        help="Use the original Kaggle ZIP instead of the public, byte-verified SDK files",
    )
    for name in ("notebook", "source", "archive", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    sys.exit(0 if replay(cli.parse_args()) else 1)
