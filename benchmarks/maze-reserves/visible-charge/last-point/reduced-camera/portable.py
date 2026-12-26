"""Compare fallback scenes in isolated installations with absent and older native JPEG helpers."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[3] / "maze-flower-approach/shared-arrow/ten-minutes"
sys.path.insert(0, str(TEN))
from audit import ledger
from camera_stream import frame_at

SAMPLES = (8, 64, 292, 868, 872, 876, 880, 896, 1796, 1844, 3120, 3832, 3840)


def sample(installed, camera, old_binary):
    sys.path.insert(0, str(installed))
    import agent
    import jpeg_rows
    if old_binary != (jpeg_rows._decoder() is not None):
        raise ValueError("Unexpected native JPEG support")
    if hasattr(jpeg_rows.MazeBoardFilter, "create_half") and jpeg_rows.MazeBoardFilter.create_half() is not None:
        raise ValueError("A fallback test unexpectedly used the reduced reader")
    readings = agent.DungeonReadings()
    rows = ledger(camera)
    states = []
    for frame in SAMPLES:
        _, image = frame_at(camera / "decisions.zst", rows, frame)
        cells, hud = agent.dungeon_scene(image, readings)
        states.append(dict(frame=frame, cells="".join(cells), hud=hud))
    return states


def compare(original, trial, camera):
    result = {}
    for mode in ("no_native_jpeg", "previous_native_jpeg"):
        comparisons = []
        for src in (original, trial):
            with TemporaryDirectory() as tmp:
                install = Path(tmp)
                for f in src.iterdir():
                    if f.suffix == ".py" or (f.suffix == ".so" and f.name != "jpeg_rows_v1.so"):
                        (install/f.name).hardlink_to(f)
                if mode == "previous_native_jpeg":
                    (install/"jpeg_rows_v1.so").hardlink_to(original/"jpeg_rows_v1.so")
                out = subprocess.check_output([sys.executable, __file__, "sample", install, camera, mode])
                comparisons.append(json.loads(out))
        if comparisons[0] != comparisons[1] or len(comparisons[0]) != len(SAMPLES):
            raise ValueError(f"Different fallback states: {mode}")
        data = json.dumps(comparisons[0],sort_keys=True).encode()
        result[mode] = dict(pictures=len(SAMPLES), boards_and_huds_matched=True, frame_numbers=SAMPLES,
                            readings_sha256=sha256(data).hexdigest())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="operation",required=True)
    collect = commands.add_parser("sample")
    collect.add_argument("installed",type=Path)
    collect.add_argument("camera",type=Path)
    collect.add_argument("mode")
    check = commands.add_parser("compare")
    for name in ("original","trial","camera","result"):
        check.add_argument(name,type=Path)
    args = cli.parse_args()
    if args.operation == "sample":
        print(json.dumps(sample(args.installed,args.camera,args.mode=="previous_native_jpeg")))
    else:
        args.result.write_text(json.dumps(compare(args.original,args.trial,args.camera),indent=2)+"\n")
