"""Match each acknowledged early input to consecutive original 20 Hz pictures."""

import argparse
import gzip
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check import confirmed, slide


def next_boards(before, arrow):
    after, _ = slide(before, arrow)
    if list(before) == after:
        return set()
    return {
        tuple(after[:i] + [spawn] + after[i + 1 :])
        for i, tile in enumerate(after)
        if tile == 0
        for spawn in (2, 4)
    }


def judge(event, pictures, ack, closed):
    if not ack:
        return "unconfirmed input"
    middle = next_boards(event["before"], event["prior_key"])
    if not pictures or not closed:
        return "unresolved"
    endpoint = tuple(pictures[-1]["board"])
    if pictures[-1]["last"] < closed - 1:
        return "unresolved"
    seen = [
        tuple(row["board"]) for row in pictures[:-1] if tuple(row["board"]) in middle
    ]
    if any(endpoint in next_boards(board, event["arrow"]) for board in seen):
        return "both slides pictured"
    if endpoint in middle or endpoint == tuple(event["before"]):
        return "only an earlier board pictured"
    if any(endpoint in next_boards(board, event["arrow"]) for board in middle):
        return "compatible endpoint, intermediate unseen"
    return "incompatible settled endpoint"


def inspect(run, study, modules):
    sys.path.insert(0, str(modules))
    import agent

    rows = {
        r["frame"]: r
        for r in map(
            json.loads,
            gzip.decompress((study / "boards.jsonl.gz").read_bytes()).splitlines(),
        )
    }
    samples = json.loads((run / "pictures.json").read_bytes())
    images = {}
    for sample in samples:
        for seconds, key in [*sample["recent"], (sample["seconds"], sample["image"])]:
            frame = round(seconds * 20)
            assert images.setdefault(frame, key) == key
    events = json.loads((study / "early-arrows.json").read_bytes())["events"]
    result = []
    for e in events:
        start = e["frame"]
        assert rows[start]["key"] == e["arrow"] and images[start] == e["picture"]
        assert images[e["prior_frame"]] == e["previous_picture"]
        stop = next((f for f in sorted(rows) if f > start and rows[f]["key"]), None)
        end = min(stop or max(rows), start + 24)
        decisions = list(range(e["prior_frame"], end + 1, 4))
        ack = len(decisions) >= 4 and all(
            a in rows
            and b in rows
            and confirmed(rows[b]["previous"], rows[a]["tool"], b)
            for a, b in itertools.pairwise(decisions)
        )
        if not all(f in images for f in range(e["prior_frame"], end + 1)):
            ack = False
        settled = []
        readings = {}
        series = []
        for f in range(e["prior_frame"] + 1, end + 1):
            key = images.get(f)
            if key is not None and key not in readings:
                raw = (run / "pictures" / (key + ".jpg")).read_bytes()
                assert sha256(raw).hexdigest() == key
                ranks = agent.sliding_board(
                    agent.game_thumbnail(raw, 512), e["geometry"]
                )
                readings[key] = (
                    tuple(2**r if r else 0 for r in ranks) if ranks else None
                )
            series.append((f, key, readings.get(key)))
        for board, group in itertools.groupby(series, key=lambda row: row[2]):
            span = list(group)
            if board and len(span) >= 2:
                settled.append(
                    {
                        "first": span[0][0],
                        "last": span[-1][0],
                        "board": board,
                        "first_picture": span[0][1],
                        "last_picture": span[-1][1],
                    }
                )
        status = judge(e, settled, ack, end)
        result.append(
            {
                "frame": start,
                "next_arrow_frame": stop,
                "last_checked": end,
                "acknowledged": start + 4 in rows
                and confirmed(rows[start + 4]["previous"], "press_key", start + 4),
                "unbroken_evidence": ack,
                "outcome": status,
                "consecutive_readings": settled,
            }
        )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "study", "modules"):
        p.add_argument(name, type=lambda s: Path(s).resolve())
    print(json.dumps(inspect(**vars(p.parse_args())), indent=2))
