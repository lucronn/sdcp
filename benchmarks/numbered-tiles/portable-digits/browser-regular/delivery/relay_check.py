"""Replay the original Linux puzzle photographs through the public notebook's real SDK endpoint."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

PACKAGE = "4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"
CONTROLS = "Click on a tile to slide it towards the hole."
GOAL = "Slide the tiles into numerical order from the top left, with the hole in the bottom right corner."


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def compare(server, stream, side, width, output):
    from gga.protocol import Observation, tools
    from kaggle_evaluation.gga_gateway import (
        _parse_action,
        _serialize_observation,
        _serialize_tools,
    )

    original = read(stream / "result.json")
    held = {"keys": [], "buttons": [], "pointer": None}
    catalog = _serialize_tools(tools(width, 700))
    checks = []
    with output.open("x") as log:
        for line in (stream / "turns.jsonl").read_bytes().splitlines():
            row = json.loads(line)
            photo = stream / "pictures" / (row["jpeg"] + ".jpg")
            assert digest(photo) == row["jpeg"]
            info = {
                "controls": CONTROLS,
                "description": GOAL,
                "width": width,
                "height": 700,
                "fps": 20,
                "grid_frames": 4,
            }
            obs = Observation(
                photo.read_bytes(),
                row["seconds"],
                info,
                held=held,
                last_action=row["previous"],
                frame=row["frame"],
            )
            wire = _serialize_observation(obs, published=False)
            assert all(key not in wire["info"] for key in ["game_id", "title", "genre"])
            packet = server._observation_request(wire, catalog)
            reply = server.predict(packet)
            tool, params = _parse_action(reply)
            action = {"tool": tool, "params": params}
            has_error = "error" in (reply.get("meta") or {})
            exact = action == row["action"] and not has_error
            logged = {
                "frame": row["frame"],
                "seconds": row["seconds"],
                "jpeg": row["jpeg"],
                "held": held,
                "previous": row["previous"],
                "expected": row["action"],
                "reply": reply,
                "exact": exact,
            }
            log.write(json.dumps(logged, separators=(",", ":")) + "\n")
            checks.append(logged)
            # The original only issued instant clicks and skips. The SDK keeps the
            # pointer at the last clicked coordinates and releases both buttons.
            previous = row["action"]
            if previous["tool"] == "click":
                held = {
                    "keys": [],
                    "buttons": [],
                    "pointer": [previous["params"]["x"], previous["params"]["y"]],
                }
            else:
                assert previous["tool"] == "skip"
    assert original["turns"] == len(checks) and original["finished"]
    return {
        "side": side,
        "seed": original["seed"],
        "turns": len(checks),
        "matches": sum(r["exact"] for r in checks),
        "clicks": sum(r["reply"]["tool"] == "click" for r in checks),
        "skips": sum(r["reply"]["tool"] == "skip" for r in checks),
        "errors": sum("error" in (r["reply"].get("meta") or {}) for r in checks),
        "terminal": checks[-1]["reply"]["tool"],
        "first_mismatch": next((r["frame"] for r in checks if not r["exact"]), None),
        "catalog_tools": len(catalog),
    }


def run(args):
    ids = read(args.study / "frozen.json")
    assert (
        digest(args.kit) == PACKAGE
        and digest(args.book) == ids["candidate"]
        and digest(args.source) == ids["source"]
    )
    evidence = args.study / "debian-originals.tar.gz"
    assert digest(evidence) == read(args.study / "results.json")["evidence_sha256"]
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        sdk = work / "sdk"
        gateway_kit = work / "organizer"
        runner = work / "launcher"
        runner.mkdir()
        with ZipFile(args.kit) as archive:
            for entry in archive.infolist():
                path = Path(entry.filename)
                if (
                    path.parts
                    and path.parts[0]
                    in {
                        "gga",
                        "kaggle_evaluation",
                        "games.json",
                        "assets.sha256",
                        "dataset_provenance.json",
                    }
                    and not path.is_absolute()
                    and ".." not in path.parts
                ):
                    archive.extract(entry, gateway_kit)
        for package in ("gga", "kaggle_evaluation"):
            shutil.copytree(gateway_kit / package, sdk / package)
        assert not (sdk / "games.json").exists() and not (sdk / "assets").exists()
        with tarfile.open(args.source) as source:
            for name in ["practice_notebook.py", "practice_grid.py"]:
                (runner / name).write_bytes(source.extractfile(name).read())
        raw = work / "original"
        with tarfile.open(evidence) as arc:
            arc.extractall(raw, filter="data")
        os.environ["GGA_ROOT"] = str(gateway_kit)
        sys.path[:0] = [str(gateway_kit), str(runner)]
        from kaggle_evaluation.gga_gateway import GGAGateway
        from practice_notebook import wait_for_server

        (work / "share").mkdir()
        participant = work / "participant"
        participant.mkdir()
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
        expected_helpers = [
            "change_grid_v1.so",
            "clear_search_v1.so",
            "jpeg_rows_v1.so",
            "mask_windows_v1.so",
            "merge_board_v1.so",
            "race_resize_v1.so",
        ]
        with (out / "participant.log").open("x") as log:
            process = subprocess.Popen(
                [sys.executable, runner / "practice_notebook.py", "--serve", args.book],
                cwd=participant,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
            )
            gateway = None
            try:
                port, book = wait_for_server(process, participant)
                assert (
                    book == ids["candidate"]
                    and digest(participant / "agent.py") == ids["agent"]
                )
                assert (
                    digest(participant / "numbered_tile_fonts.py")
                    == ids["numbered_fonts"]
                )
                helpers = sorted(p.name for p in participant.glob("*.so"))
                assert helpers == expected_helpers
                # GGAGateway's client uses the regular organizer protocol; the
                # practice binding puts the service on a private loopback port.
                gateway = GGAGateway(
                    competition_data_folder=gateway_kit,
                    file_share_dir=str(work / "share"),
                )
                (name,) = gateway.server_names
                gateway.get_client(name).close()
                gateway._attach_client(name, port)
                gateway.set_response_timeout_seconds(gateway.timeout_seconds)
                ping = gateway.predict({"ping": True})
                assert ping == {"ready": True}
                games = [
                    compare(
                        gateway,
                        raw / "live" / f"candidate-{side}",
                        side,
                        width,
                        out / f"{side}x{side}.jsonl",
                    )
                    for side, width in [(3, 840), (4, 800)]
                ]
                after = gateway.predict({"ping": True})
                assert after == ping and process.poll() is None
                report = {
                    "notebook": book,
                    "source": ids["source"],
                    "original_evidence": digest(evidence),
                    "organizer_zip": PACKAGE,
                    "os": platform.system(),
                    "architecture": platform.machine(),
                    "python": platform.python_version(),
                    "cells": sum(
                        c["cell_type"] == "code" for c in read(args.book)["cells"]
                    ),
                    "api_sha256": digest(
                        sdk / "kaggle_evaluation/gga/gga_inference_server.py"
                    ),
                    "compiled_helpers": helpers,
                    "one_participant": True,
                    "ready_before": ping,
                    "ready_after": after,
                    "games": games,
                    "replies": sum(g["turns"] for g in games),
                    "exact": sum(g["matches"] for g in games),
                }
                report["passed"] = all(
                    g["turns"] == g["matches"]
                    and g["errors"] == 0
                    and g["terminal"] == "skip"
                    for g in games
                )
                save(out / "relay.json", report)
            finally:
                if gateway:
                    gateway.get_client(name).close()
                if process.poll() is None:
                    process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    print(json.dumps(report, indent=2))
    return report["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["kit", "book", "source", "study", "output"]:
        parser.add_argument(name, type=lambda v: Path(v).resolve())
    sys.exit(0 if run(parser.parse_args()) else 1)
