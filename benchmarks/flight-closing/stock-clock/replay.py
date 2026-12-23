"""Compare the compact worker's retained originals with the complete decision recording."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from balances import evaluate, photo, read, verify_witnesses


def replay(folder):
    from practice_hud import FlightBalancePictures
    measurement = evaluate(folder)
    rows = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    if (folder/"last-pair.json").is_file():
        photos = folder/"decision-pictures"
        final = read(folder/"last-pair.json")
    else:
        photos = folder/"pictures"
        final = read(folder/"pictures.json")[-1]["recent"][-2:]
    with TemporaryDirectory() as temporary:
        directory = Path(temporary)/"flight-balances"
        tracker = FlightBalancePictures(directory)
        for row in rows:
            tracker.observe(row,photo(photos,row["image_sha256"]))
        ledger = read(folder/"practice.json")["flight_earnings"]
        compact = tracker.save(ledger,[(s,photo(photos,k)) for s,k in final])
        expected = [{k:leg[k] for k in ("first_s","last_s","pictures")} for leg in measurement["legs"]]
        assert compact["legs"] == expected
        assert compact["unique_pictures"] == measurement["witness_pictures"]
        assert compact["bytes"] == measurement["witness_bytes"]
        assert len(verify_witnesses(measurement["legs"],directory)) == compact["unique_pictures"]
        assert {f.stem for f in directory.iterdir()} == {r["sha256"] for leg in expected
                for group in leg["pictures"].values() for r in group}
    return measurement


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("updated_source",type=Path)
    cli.add_argument("flight",type=Path)
    args = cli.parse_args()
    sys.path.insert(0,str(args.updated_source.resolve()))
    print(json.dumps(replay(args.flight.resolve()),indent=2,allow_nan=False))
