"""Check each released-SDK reply against the corresponding original live turn."""

import argparse
import json
import tarfile
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen


def read(path):
    return json.loads(path.read_bytes())


def lines(data):
    return [json.loads(line) for line in data.splitlines()]


def check(study, *, fetch_release=False):
    folder = study / "delivery"
    ids = read(study / "frozen.json")
    release = read(folder / "release.json")
    report = read(folder / "relay.json")
    assert (
        release["book"] == release["rebuild"] == report["notebook"] == ids["candidate"]
    )
    assert report["source"] == release["source"] == ids["source"]
    assert (
        report["organizer_zip"]
        == "4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"
    )
    assert report["one_participant"] and report["ready_before"] == report[
        "ready_after"
    ] == {"ready": True}
    assets = {
        "sdcp-contest.ipynb": ids["candidate"],
        "practice-source.tar.gz": ids["source"],
    }
    assert len(release["downloads"]) == 4
    assert {(r["asset"], r["kind"]) for r in release["downloads"]} == {
        (n, k) for n in assets for k in ("tag", "latest")
    }
    for row in release["downloads"]:
        name = row["asset"]
        assert row["sha256"] == assets[name]
        expected_link = (
            "https://github.com/lucronn/sdcp/releases/latest/download/"
            if row["kind"] == "latest"
            else "https://github.com/lucronn/sdcp/releases/download/browser-digit-reference/"
        )
        assert row["url"] == expected_link + name
        # A historical study follows its permanent tag after future releases.
        if fetch_release and row["kind"] == "tag":
            with urlopen(
                Request(row["url"], headers={"User-Agent": "SDCP-release-evidence"}),
                timeout=60,
            ) as response:
                data = response.read()
            assert (
                len(data) == row["bytes"] and sha256(data).hexdigest() == assets[name]
            )
            if name.endswith(".ipynb"):
                assert (
                    sum(c["cell_type"] == "code" for c in json.loads(data)["cells"])
                    == report["cells"]
                )
    bundle = study / "debian-originals.tar.gz"
    assert (
        sha256(bundle.read_bytes()).hexdigest()
        == report["original_evidence"]
        == read(study / "results.json")["evidence_sha256"]
    )
    with tarfile.open(bundle) as original:
        totals = []
        for summary in report["games"]:
            side = summary["side"]
            live = lines(
                original.extractfile(f"live/candidate-{side}/turns.jsonl").read()
            )
            replies = lines((folder / f"{side}x{side}.jsonl").read_bytes())
            assert len(live) == len(replies) == summary["turns"]
            exact = clicks = skips = errors = 0
            mismatch = None
            previous_pointer = None
            for turn, row in zip(live, replies, strict=True):
                assert all(
                    row[key] == turn[key]
                    for key in ("frame", "seconds", "jpeg", "previous")
                )
                assert row["expected"] == turn["action"] and row["held"] == {
                    "keys": [],
                    "buttons": [],
                    "pointer": previous_pointer,
                }
                data = original.extractfile(
                    f"live/candidate-{side}/pictures/{turn['jpeg']}.jpg"
                ).read()
                assert sha256(data).hexdigest() == row["jpeg"]
                reply = row["reply"]
                err = "error" in (reply.get("meta") or {})
                same = (
                    not err
                    and {key: reply[key] for key in ("tool", "params")}
                    == turn["action"]
                )
                assert same == row["exact"]
                if not same and mismatch is None:
                    mismatch = turn["frame"]
                clicks += reply["tool"] == "click"
                skips += reply["tool"] == "skip"
                errors += err
                exact += same
                if turn["action"]["tool"] == "click":
                    previous_pointer = [turn["action"]["params"][k] for k in ("x", "y")]
            assert (exact, clicks, skips, errors, mismatch) == tuple(
                summary[k]
                for k in ("matches", "clicks", "skips", "errors", "first_mismatch")
            )
            assert live[-1]["board"] == [*range(1, side * side), 0]
            assert summary["terminal"] == replies[-1]["reply"]["tool"] == "skip"
            totals.append((side, len(replies), exact, clicks, errors))
    assert [r[:3] for r in totals] == [(3, 22, 22), (4, 59, 59)]
    assert sum(r[3] for r in totals) == 79 and sum(r[4] for r in totals) == 0
    assert report["passed"] and report["replies"] == report["exact"] == 81
    return {
        "replies": report["exact"],
        "clicks": 79,
        "solved_board_skips": 2,
        "notebook": report["notebook"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--fetch-release", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            check(args.study.resolve(), fetch_release=args.fetch_release), indent=2
        )
    )
