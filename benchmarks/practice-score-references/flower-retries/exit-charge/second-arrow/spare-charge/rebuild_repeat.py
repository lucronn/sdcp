"""Compare every delivered picture and reply in the locally rebuilt notebook's December repeat."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bundles import HERE, restore

SECOND = HERE / "supply-shortage"


def compare():
    identity = json.loads((SECOND / "identity.json").read_bytes())["trial"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        restore(
            SECOND / "december.tar.xz", root / "full", HERE.parent / "december.tar.xz"
        )
        restore(SECOND / "repeat.tar.xz", root / "repeat")
        traces = {}
        for label, duration in (("full", 600), ("repeat", 390)):
            directory = root / label
            receipt = json.loads((directory / "practice.json").read_bytes())
            assert (
                receipt["notebook_sha256"] == identity and receipt["game_s"] == duration
            )
            assert not any(
                receipt[k]
                for k in ("agent_errors", "dropped", "refused", "wall_capped_s")
            )
            rows = list(
                map(json.loads, (directory / "turns.jsonl").read_text().splitlines())
            )
            assert len(rows) == receipt["steps"] == duration * 5 - 1
            assert [r["frame"] for r in rows] == list(range(4, duration * 20, 4))
            traces[label] = rows
        short = traces["repeat"]
        for first, second in zip(traces["full"], short):
            assert first["image_sha256"] == second["image_sha256"]
            assert (first["tool"], first["params"]) == (
                second["tool"],
                second["params"],
            )
        peak = json.loads((SECOND / "december-score.json").read_bytes())["photograph"]
        row = short[peak["frame"] // 4 - 1]
        assert (
            row["hud"]["score"] == peak["score"]
            and row["image_sha256"]
            == sha256((SECOND / "december-peak.jpg").read_bytes()).hexdigest()
        )
        return dict(
            notebook=identity,
            matching_pictures=len(short),
            matching_controls=len(short),
            last_seconds=short[-1]["seconds"],
            pictured_peak=peak["score"],
            peak_seconds=peak["seconds"],
            peak_picture=row["image_sha256"],
        )


if __name__ == "__main__":
    result = compare()
    assert result == json.loads((SECOND / "repeat-check.json").read_bytes())
    print(result)
