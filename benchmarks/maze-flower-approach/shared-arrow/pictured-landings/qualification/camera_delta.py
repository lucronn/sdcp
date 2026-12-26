"""Package and restore byte-exact differences between two seekable contest cameras."""
from contextlib import contextmanager
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import os
import subprocess


def identity(path):
    with path.open("rb") as stream:
        return {"bytes": path.stat().st_size, "sha256": file_digest(stream, "sha256").hexdigest()}


def check(path, expected):
    if path.stat().st_size != expected["bytes"] or identity(path)["sha256"] != expected["sha256"]:
        raise ValueError(f"Camera archive does not match its manifest: {path.name}")


@contextmanager
def temporary_sibling(directory):
    with NamedTemporaryFile(dir=directory, delete=False) as stream:
        path = Path(stream.name)
    try:
        yield path
    finally:
        path.unlink(missing_ok=True)


def unpack_bytes(reference, delta, expected, output=None):
    """Verify the full reconstructed stream, optionally writing it to a temporary destination."""
    total = 0
    digest = sha256()
    with subprocess.Popen(["zstd", "-qdc", "--patch-from=" + str(reference), str(delta)],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as decoder:
        try:
            while chunk := decoder.stdout.read(1024 * 1024):
                total += len(chunk)
                if total > expected["bytes"]:
                    raise ValueError("Reconstructed camera exceeds its recorded length")
                digest.update(chunk)
                if output is not None:
                    output.write(chunk)
        finally:
            decoder.stdout.close()
        if decoder.wait() != 0:
            raise ValueError("Incomplete Zstandard camera difference")
    if total != expected["bytes"] or digest.hexdigest() != expected["sha256"]:
        raise ValueError("Reconstructed camera does not match the original")


def release_index(manifest, label, release):
    files = {name: {**pin, "release": release} for name, pin in manifest["files"].items()}
    files.update(manifest.get("external", {}))
    index = {"pairs": {label: manifest["sources"]}, "files": files}
    if manifest.get("virtual"):
        index["virtual"] = manifest["virtual"]
    return index


def metadata_bytes(manifest, label, release):
    documents = (manifest, release_index(manifest, label, release))
    return sum(len(json.dumps(doc, indent=2).encode("utf-8")) + 1 for doc in documents)


def compact(pair, release_dir, manifest, *, label="pair", release=""):
    """Replace only the release-directory link to a full trial after verifying a smaller representation."""
    sources = manifest["sources"]
    selected, trial = (sources[role + "-decisions.zst"] for role in ("parent", "trial"))
    if selected == trial:
        return
    ref_path = pair / "parent-decisions.zst"
    full_path = release_dir / trial
    expected = manifest["files"][trial]
    ref_pin = {**manifest["files"], **manifest.get("external", {})}[selected]
    check(ref_path, ref_pin)
    check(full_path, expected)
    with temporary_sibling(release_dir) as candidate:
        with candidate.open("wb") as sink:
            try:
                encoded = subprocess.run(["zstd", "-q", "-3", "-T1", "--patch-from=" + str(ref_path),
                                         "-c", str(full_path)], stdout=sink, stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                return
        if encoded.returncode or candidate.stat().st_size >= expected["bytes"]:
            return
        patch_pin = identity(candidate)
        patch_name = f"camera-{expected['sha256'][:16]}-from-{ref_pin['sha256'][:16]}-{patch_pin['sha256'][:16]}.zstpatch"
        files = dict(manifest["files"])
        del files[trial]
        files[patch_name] = patch_pin
        virtual = {**manifest.get("virtual", {}), trial: {**expected, "reference": selected, "patch": patch_name}}
        proposal = {**manifest, "files": files, "virtual": virtual}
        overhead = metadata_bytes(proposal, label, release) - metadata_bytes(manifest, label, release)
        if patch_pin["bytes"] + overhead >= expected["bytes"]:
            return
        unpack_bytes(ref_path, candidate, expected)
        os.replace(candidate, release_dir / patch_name)
        manifest.update(proposal)
        full_path.unlink()


def materialize(path, virtual, reference, delta, files):
    """Return a verified cached camera or publish a complete reconstruction with one atomic rename."""
    check(reference, files[virtual["reference"]])
    check(delta, files[virtual["patch"]])
    if path.is_file():
        try:
            check(path, virtual)
            return
        except ValueError:
            pass
    with temporary_sibling(path.parent) as stage:
        with stage.open("wb") as output:
            unpack_bytes(reference, delta, virtual, output)
        os.replace(stage, path)
