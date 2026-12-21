"""Reconcile the downloaded notebook's replies with the organizer records and original JPEGs."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from replay_notebook import CATALOG, MARKER, digest, lines, restore


def read(path):
    return json.loads(path.read_bytes())


def check(root, records, report, host):
    games = report["games"]
    assert (report["os"], report["architecture"]) == host
    assert set(games) == {
        f"{course}-{role}" for course in ("A", "B") for role in ("parent", "candidate")
    }
    for game, meta in games.items():
        source = root / game
        practice = read(source / "practice.json")
        assert (
            practice["seed"] == meta["seed"]
            and practice["notebook_sha256"] == meta["original_notebook"]
        )
        assert len(meta["helpers"]) == len(set(meta["helpers"])) == 6
        trace = records / (game + ".jsonl")
        assert digest(trace) == meta["trace_sha256"]
        counted = []
        catalog = None

        @lru_cache(maxsize=96)
        def picture(key):
            data = (root / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == key
            return data

        for p, t, r in zip(
            lines(source / "packets.jsonl"),
            lines(source / "turns.jsonl"),
            lines(trace),
            strict=True,
        ):
            catalog = p.get(CATALOG, catalog)
            wire = restore(p, catalog, picture)
            assert (
                r["request"] == p[MARKER] and r["frame"] == wire["frame"] == t["frame"]
            )
            assert (
                r["image"] == p["image"] == t["image_sha256"]
                and wire["last_action"] == t["previous"]
            )
            assert (
                r["remaining"] == wire["info"]["remaining_s"]
                and r["program_left"] == wire["program_left_s"]
            )
            assert (
                r["history"] == len(wire["history"])
                and r["seconds"] == wire["elapsed_s"]
            )
            assert r["expected"] == [t["tool"], t["params"]]
            assert r["exact"] == (r["expected"] == r["actual"] and r["error"] is None)
            counted.append(r)
        assert meta["replies"] == len(counted) == practice["steps"]
        assert meta["exact"] == sum(r["exact"] for r in counted)
        assert meta["errors"] == sum(r["error"] is not None for r in counted)
        assert meta["first_difference"] == next(
            (r for r in counted if not r["exact"]), None
        )
        assert meta["countdown"] == [counted[0]["remaining"], counted[-1]["remaining"]]
        assert meta["turns_with_active_program"] == sum(
            r["program_left"] > 0 for r in counted
        )
        assert meta["turns_with_older_pictures"] == sum(
            r["history"] > 0 for r in counted
        )
        # This is the original organizer's 60-second game budget on these two courses.
        assert all(
            r["remaining"] == round(max(0, 60 - r["seconds"]), 2) for r in counted
        )
    return {
        "expected": sum(r["replies"] for r in games.values()),
        "matches": sum(r["exact"] for r in games.values()),
    }


def verify(archive, records):
    meta = read(records / "relay.json")
    summary = read(records / "outcome.json")
    assert meta["archive"] == digest(archive) == summary["archive"]
    assert (meta["notebook"], meta["source"]) == (
        summary["notebook"],
        summary["source"],
    )
    with TemporaryDirectory() as tmp:
        with tarfile.open(archive) as bundle:
            bundle.extractall(tmp, filter="data")
        totals = check(Path(tmp), records, meta, ("Linux", "x86_64"))
        other = records.parent / "other-host"
        mac = read(other / "mac.json")
        for key in (
            "notebook",
            "source",
            "organizer_sdk",
            "organizer_registry",
            "api",
            "archive",
        ):
            assert meta[key] == mac[key]
        elsewhere = check(Path(tmp), other, mac, ("Darwin", "arm64"))
        comparison = {}
        for game in sorted(mac["games"]):
            left = tuple(lines(records / (game + ".jsonl")))
            right = tuple(lines(other / (game + ".jsonl")))
            comparison[game] = dict(
                identical_parsed_requests_and_replies=left == right,
                identical_trace_bytes=meta["games"][game]["trace_sha256"]
                == mac["games"][game]["trace_sha256"],
                mac_exact=mac["games"][game]["exact"],
                linux_exact=meta["games"][game]["exact"],
                original=len(right),
            )
        assert comparison == read(other / "comparison.json")
        assert elsewhere["expected"] == totals["expected"]
    assert (totals["expected"], totals["matches"]) == (
        summary["recorded"],
        summary["exact"],
    )
    complete = all(game["replies"] == 299 for game in meta["games"].values())
    assert summary["all_scheduled"] == complete and summary["exact_on_all"] == (
        complete and totals["matches"] == totals["expected"]
    )
    return summary


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("records", type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(args.archive, args.records), indent=2))
