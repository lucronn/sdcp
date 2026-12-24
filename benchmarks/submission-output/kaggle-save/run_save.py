"""Execute the exact Kaggle client payload with Jupyter and verify the mounted SDK's save."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from submission_output import audit_file


def check_output(path):
    schema = pq.read_schema(path)
    if schema.names != ["game_id", "score"] or not (
        (pa.types.is_string(schema.field("game_id").type)
         or pa.types.is_large_string(schema.field("game_id").type))
        and pa.types.is_float64(schema.field("score").type)
    ):
        raise ValueError("Unexpected Kaggle output schema")
    report = audit_file(path)
    if report["kind"] != "save_placeholder":
        raise ValueError("Expected the organizer's ordinary notebook save")
    return {"rows": report["rows"], "schema": {f.name: str(f.type) for f in schema},
            "sha256": sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}


def execute(folder, working, result):
    from nbclient import NotebookClient
    import nbformat

    wire = (folder / "upload.ipynb").read_bytes()
    measurement = json.loads((folder / "serialization.json").read_bytes())
    if sha256(wire).hexdigest() != measurement["upload_sha256"]:
        raise ValueError("The serialized upload changed")
    if not working.is_dir() or any(working.iterdir()):
        raise ValueError("The notebook needs a clean working directory")
    book = nbformat.reads(wire.decode("utf-8"), as_version=4)
    NotebookClient(book, kernel_name="python3", timeout=300).execute(cwd=str(working))
    codes = [c for c in book.cells if c.cell_type == "code"]
    counts = [c.execution_count for c in codes]
    if len(codes) != measurement["cells"] or counts != list(range(1, len(codes) + 1)):
        raise ValueError("The released code cells were not all executed in order")
    helpers = sorted(p.name for p in working.glob("*.so"))
    for name in ("jpeg_rows", "mask_windows", "clear_search", "merge_board", "change_grid", "race_resize"):
        if name + "_v1.so" not in helpers:
            raise ValueError("The notebook did not compile its " + name + " helper")
    report = dict(**measurement, executed_cell_ids=[c.id for c in codes],
                  compiled_helpers=helpers, output=check_output(working / "submission.parquet"),
                  execution="Jupyter on Ubuntu with the pinned public Kaggle SDK")
    result.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("wire_directory", type=Path)
    cli.add_argument("working", type=Path)
    cli.add_argument("report", type=Path)
    args = cli.parse_args()
    execute(args.wire_directory, args.working.resolve(), args.report)
