"""Re-score the published Linux photographs, source transcripts and encoded comparison films."""
import argparse
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from qualification import digest, qualify, read
from film import verify


def check(study):
    evidence=study/"live-evidence.tar.gz"
    identity=read(study/"frozen.json")
    saved=read(study/"live-results.json")
    assert digest(evidence)==saved["original_sha256"]
    assert digest(study/"candidate.ipynb")==identity["candidate"]
    assert digest(study/"practice-source.tar.gz")==identity["source"]
    with TemporaryDirectory() as temp, tarfile.open(evidence) as archive:
        raw=Path(temp)
        archive.extractall(raw,filter="data")
        result=qualify(raw,identity,read(study/"hosted-board-profile.json"))
        assert result==saved["measurements"]
        diagnostics=read(study/"fresh-profile-diagnostic.json")
        for side in (3,4):
            original=json.loads((raw/f"live/candidate-{side}/turns.jsonl").read_bytes().splitlines()[0])
            item=diagnostics[str(side)]
            assert item["jpeg"]==original["jpeg"] and item["original"]==original["board"] and item["original_action"]==original["action"]
            assert item["profiles"]["candidate-minimal"]["action"]==original["action"]
            for key,profile in item["profiles"].items():
                if key.endswith("-minimal"):
                    assert not profile["available_fonts"]
                for grid in profile["grids"]:
                    if len(grid["cells"])==side*side:
                        same=sum(a==b for a,b in zip(grid["cells"],item["original"],strict=True))
                        blank=grid["cells"].count(None)
                        assert (grid["correct_cells"],grid["unread_cells"],grid["incorrect_cells"])==(same,blank,side*side-same-blank)
        for side,record in zip((3,4),saved["films"],strict=True):
            movie=study/record["file"]
            checked=verify(raw/"live",side,movie)
            assert checked["sha256"]==record["sha256"] and checked["frames"]==record["frames"]
            assert checked["duration_s"]==record["duration_s"] and checked["fps"]==record["fps"]
    decision=saved["selection"]
    assert decision["candidate"]==identity["candidate"] and decision["parent"]==identity["parent"]
    if decision["selected"]:
        assert result["qualified"] and decision["after"]==identity["candidate"]
    else:
        assert decision["before"]==decision["after"]
    return dict(verified_games=len(result["games"]),movies=len(saved["films"]),qualified=result["qualified"],
                selected=decision["selected"],candidate=identity["candidate"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",type=Path)
    args=cli.parse_args()
    print(json.dumps(check(args.study.resolve()),indent=2))
