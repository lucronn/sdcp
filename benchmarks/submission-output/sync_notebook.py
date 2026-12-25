"""Use the project's selected GitHub release for the local practice entry."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


REPOSITORY = "lucronn/sdcp"
PUBLIC = f"https://github.com/{REPOSITORY}/releases/download/"
NAME = "sdcp-contest.ipynb"


def fetch(url):
    request = Request(url, headers={"User-Agent": "sdcp-practice"})
    with urlopen(request, timeout=45) as response:
        return response.read()


def uploaded_asset(metadata, name, url):
    asset, = [item for item in metadata["assets"] if item["name"] == name]
    digest = asset.get("digest") or ""
    if (asset["state"] != "uploaded" or asset["browser_download_url"] != url
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest)):
        raise ValueError(f"Missing or inconsistent release asset {name}")
    return asset


def release_metadata(endpoint):
    if shutil.which("gh"):
        try:
            return subprocess.check_output(
                ["gh", "api", "--hostname", "github.com", endpoint],
                timeout=45, stderr=subprocess.PIPE,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if os.environ.get("GH_TOKEN"):
                raise
    return fetch(f"https://api.github.com/{endpoint}")


def selected_release(*, readme=None, include_source=False):
    if readme is None:
        head = json.loads(release_metadata(f"repos/{REPOSITORY}/git/ref/heads/main"))["object"]
        if head["type"] != "commit" or not re.fullmatch(r"[0-9a-f]{40}", head["sha"]):
            raise ValueError("Expected the current main commit from GitHub")
        readme = fetch(f"https://raw.githubusercontent.com/{REPOSITORY}/{head['sha']}/README.md").decode()
    pattern = (
        r"\[Download the selected contest notebook\]\(("
        + re.escape(PUBLIC)
        + r"([^/\s)]+)/"
        + re.escape(NAME)
        + r")\)"
    )
    matches = re.findall(pattern, readme)
    if len(matches) != 1:
        raise ValueError("Expected one selected notebook in the public project README")
    url, tag = matches[0]
    endpoint = f"repos/{REPOSITORY}/releases/tags/{tag}"
    meta = json.loads(release_metadata(endpoint))
    if meta["tag_name"] != tag or meta["draft"]:
        raise ValueError(
            f"Release metadata disagrees with the selected notebook for {tag}"
        )
    asset = uploaded_asset(meta, NAME, url)
    release = dict(
        release=tag,
        notebook=asset["digest"].removeprefix("sha256:"),
        size=asset["size"],
        url=url,
    )
    if include_source:
        name = "practice-source.tar.gz"
        source = uploaded_asset(meta, name, f"{PUBLIC}{tag}/{name}")
        release["source"] = source["digest"].removeprefix("sha256:")
    return release


def verify(data, selected):
    if (
        len(data) != selected["size"]
        or sha256(data).hexdigest() != selected["notebook"]
    ):
        raise ValueError(
            f"Notebook differs from the published {selected['release']} asset"
        )


def reconcile(registry, selected, *, check=False):
    current = registry / "current.ipynb"
    relative = Path("by-sha256") / (selected["notebook"] + ".ipynb")
    archived = registry / relative
    if archived.is_symlink() or (archived.exists() and not archived.is_file()):
        raise ValueError(f"Expected a regular notebook file at {archived}")
    if archived.is_file():
        verify(archived.read_bytes(), selected)
        if current.is_symlink() and current.readlink() == relative:
            return False
    if check:
        raise ValueError(
            f"{current} does not point to the selected {selected['release']} notebook"
        )
    with TemporaryDirectory(dir=registry) as work:
        temp = Path(work)
        archived.parent.mkdir(exist_ok=True)
        if not archived.exists():
            data = fetch(selected["url"])
            verify(data, selected)
            candidate = temp / "download"
            candidate.write_bytes(data)
            candidate.replace(archived)
        # Older workspaces can have a regular file instead of a relative link.
        if current.is_file() and not current.is_symlink():
            old = current.read_bytes()
            prior = archived.parent / (sha256(old).hexdigest() + ".ipynb")
            if prior.exists() and prior.read_bytes() != old:
                raise ValueError(
                    f"Existing archive differs from the local notebook: {prior}"
                )
            if not prior.exists():
                backup = temp / "previous"
                backup.write_bytes(old)
                backup.replace(prior)
        link = temp / "current.ipynb"
        link.symlink_to(relative)
        link.replace(current)
    return True


def sync(project, *, check=False):
    registry = project / "runs/verified-notebooks"
    if check:
        selected = selected_release()
        changed = reconcile(registry, selected, check=True)
    else:
        registry.mkdir(parents=True, exist_ok=True)
        with (registry / ".qualify.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            selected = selected_release()
            changed = reconcile(registry, selected)
    return {
        **selected,
        "changed": changed,
        "entry": "runs/verified-notebooks/current.ipynb",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path, help="Contest practice workspace")
    cli.add_argument(
        "--check",
        action="store_true",
        help="Check the link and file bytes without writing",
    )
    args = cli.parse_args()
    try:
        print(json.dumps(sync(args.project.resolve(), check=args.check), indent=2))
    except (OSError, ValueError) as exc:
        cli.exit(1, f"{exc}\n")
