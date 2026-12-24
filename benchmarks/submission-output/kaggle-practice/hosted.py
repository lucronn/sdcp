"""Verify the exact version of a private Kaggle practice notebook against its upload."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from kaggle.api.kaggle_api_extended import KaggleApi


def checked(api, upload, version):
    if version < 1:
        raise ValueError("Expected a saved Kaggle version")
    settings = json.loads((upload / "kernel-metadata.json").read_bytes())
    tag = f"{settings['id']}/{version}"
    state = api.kernels_status(tag).status.name
    with TemporaryDirectory() as tmp:
        api.kernels_pull(tag, tmp, metadata=True, quiet=True)
        remote = json.loads((Path(tmp) / "kernel-metadata.json").read_bytes())
        fields = ("id", "kernel_type", "language", "is_private", "enable_internet",
                  "enable_gpu", "enable_tpu", "competition_sources", "dataset_sources", "kernel_sources", "model_sources")
        if any(settings[key] != remote[key] for key in fields):
            raise ValueError("Hosted settings differ from the staged practice")
        def cells(root, name):
            return [(c["id"], c["cell_type"], "".join(c["source"]))
                    for c in json.loads((root / name).read_bytes())["cells"]]
        local_cells = cells(upload, settings["code_file"])
        if local_cells != cells(Path(tmp), remote["code_file"]):
            raise ValueError("Hosted source differs from the checked practice upload")
        return {"version": version, "state": state,
                "code_sha256": sha256(local_cells[0][2].encode()).hexdigest(),
                **{key: remote[key] for key in fields if key != "id"}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upload", type=Path)
    parser.add_argument("version", type=int)
    args = parser.parse_args()
    api = KaggleApi()
    api.authenticate()
    print(json.dumps(checked(api, args.upload, args.version), indent=2))
