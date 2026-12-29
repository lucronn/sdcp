"""Fetch only the upstream programs and licenses used by the offline practice harness."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import re
import tarfile
from tempfile import TemporaryDirectory
from time import sleep
from urllib.error import URLError
from urllib.request import urlopen

REPO = "abagames/crisp-game-lib-games"
REVISION = "cfb39d2f988feb5918eb83697145b5a35adabf58"
TREE = "f2252915841fbdbfe3b902ad7273c4121f84ab95c3a1d8375dfe1a201a3e9aab"
RUNTIME = "https://registry.npmjs.org/crisp-game-lib/-/crisp-game-lib-1.0.2.tgz"
PACKAGE = "7dcb4ecb79f481d3768f4fc55ece6e547ef14a1e59e747224be98afb52429c52"
BUNDLE = "369a482a5341968f66c8f3df31a8fbdf4e39b92aa49b536faaa11d12d10ce6d2"


def fetch(url):
    for wait in (1, 3, 6, 0):
        try:
            with urlopen(url, timeout=25) as response:
                return response.read()
        except (URLError, TimeoutError):
            if not wait:
                raise
            sleep(wait)


def git_id(data):
    return sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def programs(root):
    """Recheck cached files against the pinned Git tree, including the upstream notice."""
    files = {p.relative_to(root).as_posix(): git_id(p.read_bytes())
             for p in [root / "LICENSE.txt", *sorted(root.glob("docs/*/main.js"))]}
    if sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() != TREE:
        raise ValueError("Source collection does not match the registered revision")
    if sha256((root / "bundle.js").read_bytes()).hexdigest() != BUNDLE:
        raise ValueError("Unexpected browser runtime")
    notice = sha256((root / "runtime-LICENSE.txt").read_bytes()).hexdigest()
    if notice != "1aa5e08f6a0fdc0c1646ae61f1d1b60e03e6995801faaa79d64e217ee92531b1":
        raise ValueError("Check license notices")
    return [root / name for name in files if name.endswith(".js")]


def download(root):
    tree = json.loads(fetch(f"https://api.github.com/repos/{REPO}/git/trees/{REVISION}?recursive=1"))
    files = {item["path"]: item["sha"] for item in tree["tree"]
             if item["path"] == "LICENSE.txt" or re.fullmatch(r"docs/[A-Za-z0-9_-]+/main.js", item["path"])}
    if tree["truncated"] or sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() != TREE:
        raise ValueError("Unexpected collection index")

    def copy_file(name):
        data = fetch(f"https://raw.githubusercontent.com/{REPO}/{REVISION}/{name}")
        if git_id(data) != files[name]:
            raise ValueError(f"Source mismatch for {name}")
        dest = root / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(data)

    copy_file("LICENSE.txt")
    archive = fetch(RUNTIME)
    if sha256(archive).hexdigest() != PACKAGE:
        raise ValueError("Unexpected package version")
    with tarfile.open(fileobj=BytesIO(archive), mode="r:gz") as tar:
        (root / "runtime-LICENSE.txt").write_bytes(tar.extractfile("package/LICENSE.txt").read())
        (root / "bundle.js").write_bytes(tar.extractfile("package/docs/bundle.js").read())
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(copy_file, (name for name in files if name.endswith(".js"))))
    programs(root)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    cache = parser.parse_args().cache.resolve()
    if not cache.exists():
        cache.parent.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=cache.parent) as work:
            stage = Path(work) / "collection"
            stage.mkdir()
            download(stage)
            stage.rename(cache)
    print(len(programs(cache)), "programs verified", REVISION, BUNDLE)
