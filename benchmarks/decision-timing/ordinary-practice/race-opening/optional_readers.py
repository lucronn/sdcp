"""Play the recorded title once with the built readers, and once with Pillow alone."""

import json
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace


def first(folder, official, title):
    sys.path[:0] = [str(folder), str(official)]
    import agent
    import jpeg_rows

    info = dict(json.loads((official / "games.json").read_bytes())["games"]["off_line"])
    info["grid_frames"] = 4
    image = title.read_bytes()
    obs = SimpleNamespace(
        frame=4, elapsed_s=0.2, image=image, info=info, last_action=None
    )
    player = agent.Agent()
    ready = {
        "jpeg_registered": "JPEG" in agent.Image.OPEN,
        "jpeg_cache": jpeg_rows._decoder.cache_info().currsize,
        "label_cache": agent.change_scan.label_reader.cache_info().currsize,
        "table_cache": agent.race_color_tables.cache_info().currsize,
    }
    move = player.step(obs, [])
    return {
        "agent": sha256((folder / "agent.py").read_bytes()).hexdigest(),
        "jpeg": sha256(image).hexdigest(),
        "numpy": agent.np is not None,
        "native_jpeg": jpeg_rows._decoder() is not None,
        "native_labels": agent.change_scan.label_reader() is not None,
        "ready": ready,
        "action": [move.tool, move.params],
    }


def exercise(work, official, title):
    import PIL

    ids = json.loads((Path(__file__).parent / "mac-build.json").read_bytes())
    result = {}
    for role in ("parent", "trial"):
        served = work / "measurements" / ("01-" + role) / "notebook"
        with TemporaryDirectory() as tmp:
            portable = Path(tmp)
            for source in served.glob("*.py"):
                shutil.copyfile(source, portable / source.name)
            (portable / "PIL").symlink_to(Path(PIL.__file__).parent)
            for mode, folder, flags in (
                ("native", served, []),
                ("pillow", portable, ["-S"]),
            ):
                cmd = [
                    sys.executable,
                    "-I",
                    *flags,
                    __file__,
                    "--child",
                    folder,
                    official,
                    title,
                ]
                report = json.loads(subprocess.check_output(cmd, cwd=portable))
                assert (
                    report["agent"]
                    == ids["parent_agent" if role == "parent" else "candidate_agent"]
                )
                assert report["action"] == ["press_key", {"key": "Space"}]
                enabled = mode == "native"
                assert all(
                    report[k] == enabled
                    for k in ("numpy", "native_jpeg", "native_labels")
                )
                if role == "trial":
                    assert report["ready"] == {
                        "jpeg_registered": True,
                        "jpeg_cache": int(enabled),
                        "label_cache": int(enabled),
                        "table_cache": int(enabled),
                    }
                else:
                    assert report["ready"]["table_cache"] == 0
                result[role + "_" + mode] = report
    return result


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[0] == "--child":
        result = first(*(Path(x).resolve() for x in args[1:]))
    else:
        result = exercise(*(Path(x).resolve() for x in args))
    print(json.dumps(result, indent=2))
