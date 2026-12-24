"""Check a third native game against the archived Mac control and store only new pictures."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit_pair import audit
from pack_pair import digest
sys.path.insert(0, str(HERE.parents[1]))
from january_archive import pack, restore, picture_names, RECEIPTS


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def compare_game(root, stages, control_asset, control_record, contender, board, output):
    assert digest(control_asset) == control_record["sha256"]
    assert control_asset.name == control_record["asset"] and control_record["complete"]
    with TemporaryDirectory(dir=root) as temp:
        work = Path(temp)
        old = work / (board + "-released")
        new = work / (board + "-trial")
        subprocess.run(["tar", "--zstd", "-xf", control_asset, "-C", work, old.name], check=True)
        new.symlink_to(contender.resolve(), target_is_directory=True)
        result = audit(stages, work, board, builds=HERE / "builds.json")
        new.unlink()
        target = output / ("mac-" + board + "-flower-delta.tar.zst")
        asset = pack(old, contender, target, folder_name=new.name)
        subprocess.run(["tar", "--zstd", "-xf", target, "-C", work], check=True)
        restore(old, new)
        for name in RECEIPTS:
            assert digest(new / name) == digest(contender / name)
        assert picture_names(contender) == picture_names(new)
        assert audit(stages, work, board, builds=HERE / "builds.json") == result
        asset.update(asset=target.name, baseline=control_asset.name, baseline_sha256=control_record["sha256"])
        write(output / (board + "-scores.json"), result)
        write(output / (board + "-archive.json"), asset)
        return result, asset


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("stages", "record", "trial", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("board")
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    record = json.loads(a.record.read_bytes())
    result, asset = compare_game(a.output, a.stages.resolve(), a.record.parent / record["asset"],
                                 record, a.trial, a.board, a.output)
    print(a.board, "complete clock", result["complete_clock"], "valid", result["valid_comparison"],
          {role: result["comparison"][role]["best"] for role in ("release", "trial")}, asset)
