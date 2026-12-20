"""Replay two real archived grid gaps through the ordinary practice evidence consumer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def source(tape, tag):
    def data(name):
        return tape.extractfile(tag + "/" + name).read()
    origin = json.loads(data("origin.json"))
    turns = list(map(json.loads, data("turns.jsonl").splitlines()))
    assert len(turns) == 2 and origin["lines"][1] == origin["lines"][0] + 1
    pictures = [data(str(row["frame"]) + ".jpg") for row in turns]
    assert all(sha256(p).hexdigest() == r["image_sha256"] and len(p) == r["image_bytes"]
               for p,r in zip(pictures,turns,strict=True))
    return origin,turns,pictures


def consume(folder, case, store):
    from practice_notebook import Observations
    _,turns,pictures = case
    (folder / "opening").mkdir(parents=True)
    witness = Observations("sample", folder, hash_frames=True)
    witness.gap_pictures = store
    for row, picture in zip(turns, pictures, strict=True):
        packet = dict(elapsed_s=row["seconds"],frame=row["frame"],image=picture,
                      last_action=row["previous"],grid_frames=row["grid_frames"],fps=row["fps"])
        witness.receive(packet, dict(tool=row["tool"],params=row["params"]), row["relay_ms"])
    witness.finish()
    assert witness.previous_gap_picture is None
    return [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]


def collect_pair(folder, case, store):
    _,turns,pictures = case
    rows = [dict(row) for row in turns]
    if store is not None:
        store.observe(None,rows[0],pictures[0])
        store.observe((rows[0],pictures[0]),rows[1],pictures[1])
    return rows


def record(folder, case, store, reader):
    from practice_grid import decision_grid
    origin,turns,_ = case
    saved = reader(folder,case,store)
    assert decision_grid(saved)["gap_receipts"] == [origin["grid_receipt"]]
    for actual,expected in zip(saved,turns,strict=True):
        for key in ("frame","seconds","tool","params","relay_ms","previous","grid_frames","fps","image_sha256"):
            assert actual[key] == expected[key], key
    assert "gap_pictures" not in saved[0]
    return saved


def verify(runner, archive):
    sys.path.insert(0,str(HERE.parent))
    if runner is not None:
        sys.path.insert(0,str(runner.resolve()))
    from practice_gap_pictures import GapPictures
    with tarfile.open(archive) as tape:
        cases = [source(tape,tag) for tag in ("linux","mac")]
    photos = {sha256(p).hexdigest():p for case in cases for p in case[2]}
    total = sum(map(len,photos.values()))
    reports = {}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for name,limit in (("exact",total),("one_byte_short",total-1),("none",0)):
            base = root / name
            base.mkdir()
            store = GapPictures(base / "gap-pictures",limit) if limit else None
            pairs = []
            for i,case in enumerate([*cases,cases[0]]):
                rows = record(base / str(i),case,store,consume if runner is not None else collect_pair)
                cell = rows[-1].get("gap_pictures")
                if store:
                    assert cell["image_sha256"] == [r["image_sha256"] for r in case[1]]
                    assert [cell["issued_frame"],cell["next_frame"]] == [r["frame"] for r in case[1]]
                    assert cell["missed_points"] == sum(case[0]["grid_receipt"][x] for x in
                                                        ("already_rendered","wall_clock_only","unresolved"))
                    pairs.append(cell["stored"])
                else:
                    assert cell is None
            output = base / "gap-pictures"
            stored = {p.stem:p.read_bytes() for p in output.glob("*.jpg")}
            assert all(sha256(buf).hexdigest() == key and buf == photos[key] for key,buf in stored.items())
            assert sum(map(len,stored.values())) <= limit
            if store:
                summary = store.summary()
                assert len(stored) == summary["distinct_images"]
                assert sum(map(len,stored.values())) == summary["saved_jpeg_bytes"]
                reports[name] = dict(**summary, admitted=pairs)
            else:
                assert not output.exists()
                reports[name] = dict(distinct_images=0)
        assert reports["exact"]["admitted"] == [True,True,True]
        assert reports["one_byte_short"]["admitted"] == [True,False,True]
    return dict(origins=[case[0] for case in cases], outcomes=reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runner",type=Path,nargs="?",help="Use the installed practice evidence consumer when supplied")
    parser.add_argument("--archive",type=Path,default=HERE / "source-turns.tar.xz")
    args = parser.parse_args()
    print(json.dumps(verify(args.runner,args.archive),indent=2))
