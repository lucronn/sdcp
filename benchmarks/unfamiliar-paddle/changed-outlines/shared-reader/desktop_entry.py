"""Load the actual desktop helper from its normal build path and verify the original editor fields."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from compare import editors, measure


def verify(project):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "desktop").mkdir()
        build = root / "compositor/.build"
        build.mkdir(parents=True)
        native = project / "compositor/sdcp_change_grid.c"
        wrapper = project / "desktop/change_scan.py"
        shutil.copyfile(wrapper, root / "desktop/change_scan.py")
        subprocess.run(["cc", "-std=c11", "-O3", "-fPIC", "-shared", native, "-o", build / "change_grid.so"], check=True)
        sys.path.insert(0, str(root))
        from desktop.change_scan import contrast_reader, ContrastOutline
        fn = contrast_reader()
        if fn is None:
            raise RuntimeError("The ordinary desktop loader did not find its native helper")
        masks = sha256()
        frames = updated = 0
        for sequence in editors():
            reader = ContrastOutline(fn)
            for field in sequence:
                actual = reader.read(field, 35).tobytes()
                assert actual == measure.reference(field)
                masks.update(sha256(actual).digest())
                frames += 1
                updated += reader.updated
        return dict(frames=frames, recomputed=updated, masks_sha256=masks.hexdigest(),
                    desktop_wrapper_sha256=sha256(wrapper.read_bytes()).hexdigest(),
                    compositor_source_sha256=sha256(native.read_bytes()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve()), indent=2))
