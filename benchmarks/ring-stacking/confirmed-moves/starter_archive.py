"""Package the genuine public starter circuit and validate the extracted control ledger."""
from argparse import ArgumentParser
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from starter_circuit import compare


def pack(directory, output):
    expected = compare([directory])
    names = ["practice.json","gga_run_details.json","submission.parquet",
             "comparison/turns.jsonl","comparison/comparison.json"]
    if (directory/"comparison/difference.jpg").is_file():
        names.append("comparison/difference.jpg")
    for game in json.loads((directory/"practice.json").read_bytes())["game_order"]:
        folder = directory/"games"/game
        names.extend(str(p.relative_to(directory)) for p in
                     [folder/"practice.json", folder/"turns.jsonl", *sorted(folder.glob("*.jpg"))])
    with tarfile.open(output, "x:gz") as archive:
        for name in names:
            archive.add(directory/name, name, recursive=False)
    with TemporaryDirectory() as tmp, tarfile.open(output) as archive:
        archive.extractall(tmp, filter="data")
        restored = compare([Path(tmp)])
    if restored != expected:
        raise ValueError("The restored public game circuit differs")
    return restored


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(pack(args.directory,args.output),indent=2))
