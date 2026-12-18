"""Compare the selected navigator with zero and two reusable Pillow blocks."""
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tarfile
from time import thread_time_ns


def worker(project, official, recording_module, pictures, circuit, fields, count):
    sys.path[:0] = [str(project), str(official), str(recording_module)]
    from PIL import Image
    import agent
    from replay_maze_opening import Recorded, RecordedInfo
    assert Image.core.get_blocks_max() == count
    package = json.loads(gzip.decompress(circuit.read_bytes()))
    assert sha256((project / "agent.py").read_bytes()).hexdigest() == package["agent"]
    expected = package["games"]["blarglike"]["turns"][:5]
    metadata = json.loads(fields.read_text())
    observations = []
    with tarfile.open(pictures) as bundle:
        for turn, m in zip(expected, metadata, strict=True):
            o = Recorded()
            o.image = bundle.extractfile(str(turn["frame"]) + ".jpg").read()
            o.frame, o.elapsed_s, o.last_action = turn["frame"], turn["seconds"], turn["previous"]
            o.info = RecordedInfo(grid_frames=m["grid_frames"])
            assert (o.frame, o.elapsed_s, o.last_action, sha256(o.image).hexdigest()) == (
                m["frame"], m["seconds"], m["previous"], m["image_sha256"])
            observations.append(o)
    navigator = agent.DungeonNavigator()
    rows = []
    for obs, turn in zip(observations, expected, strict=True):
        before = resource.getrusage(resource.RUSAGE_SELF)
        start = thread_time_ns()
        result = navigator.step(obs)
        cost = thread_time_ns() - start
        after = resource.getrusage(resource.RUSAGE_SELF)
        action = [result.tool, result.params]
        assert action == turn["action"]
        cells, hud = navigator.last_scene
        rows.append(dict(frame=obs.frame, image=turn["sha256"], cells=sha256("".join(cells).encode()).hexdigest(),
                         hud=hud, action=action, cpu_ns=cost, minor_faults=after.ru_minflt-before.ru_minflt,
                         major_faults=after.ru_majflt-before.ru_majflt))
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(blocks=count, block_bytes=Image.core.get_block_size(), pillow=Image.__version__,
                peak_bytes=rss if sys.platform == "darwin" else rss*1024, allocation=Image.core.get_stats(),
                agent=package["agent"], rows=rows)


if __name__ == "__main__":
    if sys.argv[1] == "worker":
        print(json.dumps(worker(*map(Path, sys.argv[2:-1]), int(sys.argv[-1]))))
    else:
        host, *paths, destination = sys.argv[1:]
        assert host in ("mac", "linux")
        pairs = []
        for i in range(5):
            counts = [0, 2] if (i % 2 == 0) == (host == "mac") else [2, 0]
            pair = []
            for count in counts:
                env = dict(os.environ, PILLOW_BLOCKS_MAX=str(count))
                command = [sys.executable, __file__, "worker", *paths, str(count)]
                pair.append(json.loads(subprocess.check_output(command, env=env, text=True)))
            pairs.append(pair)
        Path(destination).write_bytes(gzip.compress(json.dumps(pairs, separators=(",", ":")).encode(), mtime=0))
