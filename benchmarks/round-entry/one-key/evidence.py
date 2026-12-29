"""Store each original JPEG once per game. Restore exactly the pictures named by every request."""
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory


class Recordings:
    def __init__(self, benchmarks):
        schema = run_path(str(benchmarks / "independent-circuit/archive.py"))
        self.files = schema["FILES"]
        self.regular = schema["regular"]
        self.take = schema["take"]
        self.private = schema["PRIVATE"]
        study = benchmarks / "round-entry"
        self.write = run_path(str(study / "rematches/cameras.py"))["write"]
        self.check_jpeg = run_path(str(study / "tour/recordings.py"))["check_jpeg"]

    def validate(self, name, data):
        if self.private.search(data):
            raise ValueError(f"Private field in {name}")

    def index(self, roles, lookup):
        """Derive the file list from the recorded strips and histories."""
        pictures = defaultdict(set)
        for role in roles:
            if not re.fullmatch("[a-z0-9-]+", role):
                raise ValueError("Invalid role name")
            ledger = json.loads(lookup(role, "pictures.json"))
            requests = lookup(role, "camera-requests.jsonl").splitlines()
            for row, line in zip(ledger, requests, strict=True):
                keys = [row["image"]]
                keys.extend(k for _, k in row["recent"])
                keys.extend(k for _, k in json.loads(line)["history"])
                for key in keys:
                    if not re.fullmatch("[a-f0-9]{64}", key):
                        raise ValueError("Invalid JPEG reference")
                    pictures[key + ".jpg"].add(role)
        return pictures

    def pack(self, folders, target):
        def fetch(role, name):
            return self.regular(folders[role] / name).read_bytes()

        folders = dict(sorted(folders.items()))
        references = self.index(folders, fetch)
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as tmp:
            path = Path(tmp) / "game.tar.xz"
            with tarfile.open(path, "x:xz", preset=3) as archive:
                for role in folders:
                    for name in self.files:
                        data = fetch(role, name)
                        self.validate(name, data)
                        self.write(archive, f"{role}/{name}", data)
                for name, roles in sorted(references.items()):
                    member = "pictures/" + name
                    data = fetch(min(roles), member)
                    self.validate(name, data)
                    self.check_jpeg(name, data)
                    assert all(fetch(role, member) == data for role in roles)
                    self.write(archive, member, data)
            restored = Path(tmp) / "restore"
            self.restore(path, folders, restored)
            for role in folders:
                assert all(fetch(role, name) == (restored / role / name).read_bytes() for name in self.files)
            os.link(path, target)
        return dict(sha256=sha256(target.read_bytes()).hexdigest(), bytes=target.stat().st_size,
                    pictures=len(references), roles=len(folders))

    def restore(self, path, roles, root):
        """Archive members can supply bytes only. The verifier chooses every destination."""
        with tarfile.open(self.regular(path), "r:xz") as archive:
            for role in sorted(roles):
                if not re.fullmatch("[a-z0-9-]+", role):
                    raise ValueError("Invalid role name")
                (root / role / "pictures").mkdir(parents=True)
                for name in self.files:
                    data = self.take(archive, f"{role}/{name}")
                    self.validate(name, data)
                    (root / role / name).write_bytes(data)
            references = self.index(roles, lambda role, name: (root / role / name).read_bytes())
            for name, owners in sorted(references.items()):
                data = self.take(archive, "pictures/" + name)
                self.validate(name, data)
                self.check_jpeg(name, data)
                primary = root / min(owners) / "pictures" / name
                primary.write_bytes(data)
                for role in owners - {min(owners)}:
                    os.link(primary, root / role / "pictures" / name)
            if archive.next() is not None:
                raise ValueError("Extra recording data")
        return len(references)
