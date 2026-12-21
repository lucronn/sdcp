"""Verify both complete practice clocks and read the frames immediately after the original peak."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def paths(study):
    retries = study.parent / "practice-score-references/flower-retries"
    prior = retries / "exit-charge/second-arrow/spare-charge"
    sys.path[:0] = [str(prior), str(retries)]
    return prior


def photo(folder, row):
    from agent import dungeon_scene

    data = (folder / "camera-pictures" / f"{row['frame']:05d}.jpg").read_bytes()
    digest = sha256(data).hexdigest()
    assert digest == row["image_sha256"]
    if not row.get("maze_tiles") or not row.get("hud"):
        return None
    board, hud = dungeon_scene(data)
    assert "".join(board) == row["maze_tiles"] and hud == row["hud"]
    return dict(frame=row["frame"], seconds=row["seconds"], picture=digest,
                key=row["params"].get("key", row["tool"]), **hud)


def measure(study, source, output):
    prior = paths(study)
    sys.path.insert(0, str(source.resolve()))
    from bundles import restore
    from score import compare, read, score, unpack
    from video import geometry, verify_score_frame

    ids = read(study / "identity.json")
    start = read(study / "peak-decision.json")["score_picture"]["frame"]
    with TemporaryDirectory() as temp:
        base = prior.parent / "december.tar.xz"
        parent, current = Path(temp) / "before", Path(temp) / "after"
        restore(prior / "supply-shortage/december.tar.xz", parent, base)
        restore(output / "december.tar.xz", current, base)
        unpack(output / "exit-pictures.tar.xz", current)
        before, old = score(parent, ids["parent"], "2026-12-11", 600)
        after, new = score(current, ids["rebuilt.ipynb"]["sha256"], "2026-12-11", 600)
        raw = read(current / "practice.json")
        assert raw["seed"] == read(parent / "practice.json")["seed"]
        assert raw["decision_grid"]["unobserved_points"] == 0
        changed = compare(old, new)
        decision = start // 4 - 1
        shot = photo(current, new[decision])
        later = [photo(current, row) for row in new[decision + 1:decision + 17]]
        parent_peak = read(prior / "supply-shortage/december-score.json")["photograph"]
        arrival = next((r for r in later if r and r["floor"] == parent_peak["floor"] + 1
                        and r["score"] == r["floor"] * r["nutrients"]), None)
        reply = new[decision + 1]["previous"]
        accepted = reply.get("ok") is True and reply["frame"] == start + 4 and reply["tool"] == new[decision]["tool"]
        accepted = accepted and not any(reply.get(k) for k in ("error", "dropped", "notice", "replaced"))
        checks = dict(same_prefix=changed["matching_prefix"] == decision and changed["first_different_control"] == start,
                      original_picture=bool(shot and shot["picture"] == parent_peak["sha256"]),
                      changed_left=bool(shot and shot["key"] == "ArrowLeft" and old[decision]["params"].get("key") == "ArrowDown"),
                      accepted=accepted, next_floor=arrival is not None, improved=after["best_score"] > before["best_score"])
        peak = max((a["peak"] for a in raw["maze_attempts"] if a["peak"]), key=lambda r: r["score"])
        movie = output / "full-december.mp4"
        assert geometry(movie) == (960, 600, len(new), "5/1")
        with (output / "full-december.jsonl").open() as log:
            assert list(map(json.loads, log)) == [[r["frame"], r["seconds"]] for r in new]
        verify_score_frame(movie, peak, (current / peak["image"]).read_bytes())
        for moment in (shot, arrival):
            if moment:
                frame = moment["frame"]
                jpeg = (current / "camera-pictures" / f"{frame:05d}.jpg").read_bytes()
                verify_score_frame(movie, dict(frame=frame, sha256=moment["picture"]), jpeg)
        return dict(parent=before, candidate=after, comparison=changed, fork=shot, arrival=arrival,
                    parent_key=old[decision]["params"].get("key", old[decision]["tool"]), peak=peak,
                    conditions=checks, qualified=all(checks.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--study", type=Path, default=HERE)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = measure(args.study.resolve(), args.source.resolve(), args.output.resolve())
    card = args.output / "fresh-december.json"
    if args.write:
        card.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(card.read_bytes())
    print("December", result["parent"]["best_score"], result["candidate"]["best_score"], result["conditions"])
