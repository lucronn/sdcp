"""Replay the pinned first four Ubuntu pairs without starting a new game."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "repeated-walk"))
from score import QUAL, read, save, score
from restore_pair import restore_pair


def replay(case, work, assets):
    first = read(HERE / "first.json")
    pin = first["artifacts"][case]
    archive = work.parent / "first.zip"
    with archive.open("xb") as target:
        subprocess.run(["gh", "api", f"repos/lucronn/sdcp/actions/artifacts/{pin['id']}/zip"],
                       stdout=target, check=True)
    with archive.open("rb") as source:
        assert archive.stat().st_size == pin["bytes"]
        assert "sha256:" + file_digest(source, "sha256").hexdigest() == pin["digest"]

    study = HERE / "study.json"
    label = f"ubuntu-{case}"
    with ZipFile(archive) as original:
        if pin["name"] == "nearby-assets-" + case:
            original.extractall(assets)
            manifest = read(assets / f"{label}-archives.json")
            index = work.parent / "original-index.json"
            save(index, dict(files=manifest["files"], pairs={label: manifest["sources"]}))
            restore_pair("ubuntu", case, assets, work, None, study_dir=HERE, qualification=QUAL,
                         scorer=score, archive_index=index)
            print(label, "reproduced the entire original scorecard")
            return
        assert pin["name"] == "nearby-first-clock-" + case
        original.extractall(work)

    origin = read(work / "environment.json")
    assert origin["commit"] == first["commit"] and origin["run_id"] == str(first["run"])
    assert origin["case"] == case
    operations = read(work / "operations.json")
    for role in read(study)["days"][case][1]:
        assert operations[role] == {"play": first[case]["play"][role], "audit": first[case]["audit"][role]}
        error = (work / f"{role}-audit.log").read_text()
        assert f"AssertionError: ({first[case]['frame']}," in error
        assert first[case]["unrounded_replay"][role] in error and first[case]["issued"] in error
        args = [work, case, role, "--study", study]
        for operation in ("stage", "audit"):
            subprocess.run([sys.executable, QUAL / "native.py", operation, *args], check=True)
        assert read(work / f"{role}-stage.json") == read(work / "evidence" / f"{role}-stage.json")
    sys.path.insert(0, str(QUAL.parents[1] / "ten-minutes"))
    from pack import pack
    pack(work / "games", work / "records", work / "evidence/pair")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=read(HERE / "study.json")["days"])
    parser.add_argument("work", type=Path)
    parser.add_argument("assets", type=Path)
    replay(**vars(parser.parse_args()))
