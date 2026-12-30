"""Replay an installed notebook on the six usual recordings with direct and drawn controls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


REGISTRATION = "08a2c1c299c4107acfb8f8303276404847651f9c2a963e06cc0853fa425c29b4"
# The archived baseline supplies the two additional pins for the installer and replay.
HELPERS = {
    "board-starts/compare.py": "da5f974d59ef705d7c7512e44cf2d2e63d02cc355fc9b4c120be527006e03321",
    "board-starts/play.py": "b29c212f9b0f4724fe3083c1feebd4308dd63af554d97a0d3306a50d526a1d10",
    "board-starts/replay.py": "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be",
    "independent-circuit/archive.py": "81c852bd4e42055f27614101bc92168674b25672828c63a3365d8b0eca9d0a78",
    "independent-circuit/circuit.py": "26661757cef3557b02b9ec9cde2facb69792981b342579d51db66a1243fe4fa7",
    "independent-circuit/grade.py": "7296311486a2f03a5bea8e78299b91d68b785623fedced53902e5c9c72fa8bfa",
    "round-entry/late-road-reply/test_late.py": "44247dd69711f9afd6a54c96f6f6c60015672bfded20db6942029f1515566ac1",
    "round-entry/one-key/counter.py": "c5f0c9bf326b9486a042c4142254502ea58eeb34b83a2a93820c9b6b5c69d8df",
    "round-entry/one-key/evidence.py": "05c4caa3bdf890d52564d66c88b1adb2e8eac4270fb3c513acb19974a921c5c3",
    "round-entry/one-key/panel.py": "42425b653acf8709eaec898db61090b098450bb94a9123b4e4bd954c1dc70d98",
    "round-entry/one-key/regrade.py": "9e2fd417d927476a439fda49f038ac4532f42e33658e62dfec188552764c9f91",
    "round-entry/one-key/sources.py": "e3f200b5682d205cbf36e43d7f72574c8a83602d075a5a0069e6b5121aa36c7f",
    "round-entry/rematches/cameras.py": "d7dadbfe2727be9cdac9cb595fa70410bbfd6926370d8e5b6674f3e274c4f3b5",
    "round-entry/round-clauses/baseline.py": "7535110c6a71a0c737786d0050798979e2d1cb53dd532353b7e03e603c2eb1ed",
    "round-entry/round-instructions/language.py": "93b01c50d8fb5412d2b64395a1eac1296ff18f2917e8a20011084e9e8e0fb595",
    "round-entry/round-instructions/panel.py": "d93820a12b440331fde59bc119661ed1ea23396091d125faa6bf6f13bc6a6d9a",
    "round-entry/round-roles/opening.py": "78095305127ccacb5f229dc82d8cfbeaf97d7e7cdd74439c05d3d980cef1ea4a",
    "round-entry/round-roles/panel.py": "1166fc42f3e4de231fc5c84b67c9e96dfa540d36dab8068f14023bf3f9d98673",
    "round-entry/single-opening/panel.py": "6d22d70606fcf6e8dfdb5e4ec161181eef6f44a392fcfd3b95d0780845ce5aff",
    "round-entry/tour/recordings.py": "e1da1093f49c80748f70e6f314a561a41f5213b36799a2a84cba841ac3a9e035",
    "submission-output/compact-policy-sources/notebook_imports.py": "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
    "unfamiliar-paddle/camera_replay.py": "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
}


def measure(args):
    rounds = args.benchmarks / "round-entry"
    study = rounds / "round-clauses"
    for name, pin in HELPERS.items():
        assert sha256((args.benchmarks / name).read_bytes()).hexdigest() == pin, name
    baseline = run_path(str(study / "baseline.py"))
    pinned, digest = baseline["pinned"], baseline["digest"]
    reader = rounds / "round-instructions/compare.py"
    opener = rounds / "single-opening/opening.py"
    assert digest(reader) == baseline["READER"] and digest(opener) == baseline["OPENING"]
    previous = run_path(str(reader))

    plan = pinned(study / "registration.json", REGISTRATION)
    lock = pinned(study / "freeze.json", plan["freeze"])
    assert plan["players"] == lock["players"] and plan["names"] == lock["games"]
    assert len(set(plan["names"])) == len(plan["names"]) == 6
    source = rounds / "restart-phrases/transfer"
    original = pinned(source / "registration.json", previous["REGISTRATION"])
    summary = pinned(source / "summary.json", previous["SUMMARY"])
    assert plan["original_registration"] == lock["source_registration"] == summary["registration"] == previous["REGISTRATION"]

    # The caller supplies the notebook pin so each installation runs in its own process.
    run_path(str(opener))["installed"](args)
    from regrade import Judge

    judge = Judge(args.benchmarks, args.kit, args.cache)
    results = {}
    for game in plan["names"]:
        case = plan["games"][game]
        old = original["games"][game]
        for key in ("date", "salt", "seed", "source", "viewport", "seconds"):
            assert old[key] == case[key], (game, key)
        folder = source / "games" / game
        report = pinned(folder / "result.json", summary["games"][game]["result"])
        assert report["registration"] == previous["REGISTRATION"] and report["game"] == game
        archive = folder / "pictures.tar.xz"
        assert archive.stat().st_size == report["archive"]["bytes"] and digest(archive) == report["archive"]["sha256"]

        direct = old["usual_controls"]
        drawn = case["registry"]["controls"]
        assert direct.split("\n", 1)[1] == drawn.split("\n", 1)[1], game
        usual = dict(old, registry=dict(old["registry"], controls=direct))
        targets = dict(direct=direct, drawn=drawn)
        with previous["recordings"](args.benchmarks, archive, report) as cameras:
            results[game] = previous["replay"](
                judge, cameras["usual"], usual, report["players"]["usual"], "usual",
                targets, {key: [] for key in targets},
            )
        for answer in results[game]["replies"].values():
            assert (answer["matched"] == 299) == (answer["first_difference"] is None), game
    return dict(notebook=args.pin, registration=REGISTRATION, original=previous["REGISTRATION"], games=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "cache", "build"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(cli.parse_args()), indent=2, allow_nan=False))
