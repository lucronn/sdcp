"""Download both original Linux records, rebuild the played notebook and recompute the host comparison."""

import json
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from study import CONFIG, HERE, results
from verify import digest, fetch, unpack
from pictures import compare_pictures


def verify_release(root):
    root.mkdir(parents=True, exist_ok=True)
    book = fetch(root, CONFIG["release"], "sdcp-contest.ipynb", CONFIG["notebook"])
    package = fetch(root, CONFIG["release"], "practice-source.tar.gz", CONFIG["source"])
    with TemporaryDirectory(dir=root) as tmp:
        tmp = Path(tmp)
        source = tmp / "source"
        with tarfile.open(package) as archive:
            archive.extractall(source, filter="data")
        rebuilt = tmp / "rebuilt.ipynb"
        subprocess.run(
            [sys.executable, "build_submission.py", rebuilt], cwd=source, check=True
        )
        assert digest(rebuilt) == digest(book)
        record = {}
        photos = {}
        archives = json.loads((HERE / "archives.json").read_bytes())
        assert set(archives) == {"aarch64", "x86_64"}
        for arch, meta in archives.items():
            raw = fetch(root, "maze-display-evidence", meta["name"], meta["sha256"])
            assert raw.stat().st_size == meta["bytes"]
            folder = tmp / arch
            unpack(raw, folder)
            row = results(folder, source)
            assert row == json.loads((folder / "results.json").read_bytes())
            assert row["machine"]["architecture"] == arch
            expected = set(CONFIG["order"])
            if row["full_trigger"]:
                expected.add("xvfb-full")
            assert set(row["games"]) == expected
            staged = row["machine"]["staging"]
            assert (
                staged["notebook"] == CONFIG["notebook"]
                and staged["source"] == CONFIG["source"]
            )
            assert staged["verified_files"] == 102 and staged["game_assets"] == 62
            record[arch] = row
            photos[arch] = compare_pictures(folder, source)
        assert record == json.loads((HERE / "results.json").read_bytes())
        assert photos == json.loads((HERE / "pictures.json").read_bytes())
        print(
            "Both Linux archives, original cameras, stock outputs and notebook build verified."
        )


if __name__ == "__main__":
    verify_release(Path(sys.argv[1]).resolve())
