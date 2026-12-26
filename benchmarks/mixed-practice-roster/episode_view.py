"""Present one organizer result and its camera to the single-game referees."""
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq


@contextmanager
def view(root, game, native, saved):
    """Present one original episode to the existing independent single-game scorers."""
    with TemporaryDirectory() as temp:
        dest = Path(temp)
        folder = root/"games"/game
        for name in ("practice.json","turns.jsonl","pictures","pictures.json"):
            (dest/name).symlink_to((folder/name).resolve())
        history = folder / "camera-requests.jsonl"
        if history.is_file():
            (dest/history.name).symlink_to(history.resolve())
        (dest/"notebook").symlink_to((root/"notebook").resolve())
        (dest/"gga_run_details.json").write_text(json.dumps({"per_game_results":[native]}))
        pq.write_table(pa.Table.from_pylist([saved]),dest/"submission.parquet")
        yield dest
