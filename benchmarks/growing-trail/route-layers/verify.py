"""Recover the reported counts and timing medians from the original public evidence."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from benchmark import BOARDS, HERE, TRAIL, digest, read
from live import score


def extract(archive, destination):
    with tarfile.open(archive) as tar:
        tar.extractall(destination, filter="data")


def timing(folder, published):
    report = read(folder/"timing.json")
    assert report == read(published)
    for board in BOARDS:
        game = TRAIL/"vacated"/f"trial-{board}.tar.xz"
        with tarfile.open(game) as tar:
            turns = [json.loads(line) for line in tar.extractfile("turns.jsonl")]
        expected = [[r["frame"],[r["tool"],r["params"]]] for r in turns]
        action_sha = sha256(json.dumps(expected,sort_keys=True).encode()).hexdigest()
        frames = [r["frame"] for r in turns]
        v = report["boards"][board]
        positions = json.loads(gzip.decompress((folder/f"{board}-positions.json.gz").read_bytes()))
        assert positions["archive"] == digest(game)
        route_frames = [r[0] for r in positions["calls"]]
        for index, pair in enumerate(v["samples"], start=1):
            for role, row in pair.items():
                assert row == read(folder/f"{board}-{index}-{role}.json")
                assert row["camera"] == positions["archive"] and row["actions"] == action_sha
                assert row["different_actions"] == row["different_routes"] == 0
                pin = read(HERE/("release.json" if role=="previous" else "candidate.json"))
                assert row["notebook"] == pin["notebook"]
                assert row["trail"] == read(HERE/"boards.json")[role]
                raw = folder/row["raw"]
                assert digest(raw) == row["raw_sha256"]
                timings = json.loads(gzip.decompress(raw.read_bytes()))
                assert timings["frames"] == frames and len(frames) == row["turns"] == 2999
                assert timings["route_frames"] == route_frames and len(route_frames) == row["route_calls"]
                for key, ticks in (("step_ns",frames),("route_ns",route_frames)):
                    assert len(timings[key])==len(ticks) and min(timings[key])>0 and sum(timings[key])==row[key]
        med = {role:{key:median(p[role][key] for p in v["samples"]) for key in ("step_ns","route_ns")}
               for role in ("previous","candidate")}
        assert len(v["samples"]) == 3 and v["medians"] == med
        gain = {key:med["previous"][key]/med["candidate"][key] for key in ("step_ns","route_ns")}
        assert gain == v["speedup"] and v["equivalent"]
        assert v["passed"] == (gain["step_ns"] >= 1/.95 and gain["route_ns"] >= 2)


def verify(assets):
    for name, row in read(HERE/"archives.json").items():
        path = assets/name
        assert path.stat().st_size==row["bytes"] and digest(path)==row["sha256"], name
    with TemporaryDirectory() as temp:
        root=Path(temp)
        for host in ("mac","ubuntu","ubuntu-first"):
            extract(assets/f"{host}-timings.tar.gz", root/host)
            timing(root/host, HERE/f"{host}.json")
        extract(assets/"fresh-games.tar",root/"fresh")
        score(root/"fresh",root/"fresh.json")
        assert read(root/"fresh.json") == read(HERE/"fresh.json")
        with tarfile.open(assets/"stock-replays.tar.gz") as tar:
            for name,row in read(HERE/"stock.json")["games"].items():
                ledger = [json.loads(line) for line in gzip.decompress(tar.extractfile(name+".jsonl.gz").read()).splitlines()]
                assert len(ledger) == row["matches_fresh"] == row["matches_live"] == 149
                assert [frame for frame, _, _, _ in ledger] == list(range(4, 600, 4))
                assert all(len(wire) == 64 and actual == recorded for _, wire, recorded, actual in ledger)
    game=digest(TRAIL/"vacated/trial-holdout.tar.xz")
    for order,run in read(HERE/"attribution.json").items():
        assert run["original_game"]==game and run["order"]==order
        assert run["previous_notebook"]==read(HERE/"release.json")["notebook"]
        assert run["candidate_notebook"]==read(HERE/"candidate.json")["notebook"]
        for tag,row in zip(order,run["samples"],strict=True):
            assert row["route"]=={"A":"previous","B":"candidate"}[tag] and row["matches"]==2999
            assert sum(row["components_ns"].values())+row["residual_ns"]==row["full_ns"]
    print("All timing suites, four live games, four stock replays and every release file verified.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets",type=Path)
    verify(parser.parse_args().assets)
