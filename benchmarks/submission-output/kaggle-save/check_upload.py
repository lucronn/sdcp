"""Exercise Kaggle's real upload serializer offline and save the notebook it would send."""

import argparse
from contextlib import nullcontext
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from unittest.mock import Mock, patch

from kaggle.api.kaggle_api_extended import KaggleApi

from stage import COMPETITION, METADATA, NAME, metadata, verify


def capture(folder, selection, owner):
    raw = (folder / NAME).read_bytes()
    verify(raw, selection)
    settings = metadata(owner, selection)
    if json.loads((folder / METADATA).read_bytes()) != settings:
        raise ValueError("The staged settings differ from the intended private run")

    api = KaggleApi()
    transport = Mock()
    save = transport.kernels.kernels_api_client.save_kernel
    with patch.object(api, "build_kaggle_client", return_value=nullcontext(transport)):
        api.kernels_push(str(folder))

    save.assert_called_once()
    request = save.call_args.args[0]
    if not (request.slug == settings["id"] and request.new_title == settings["title"]
            and request.kernel_type == "notebook" and request.language == "python"
            and request.is_private and not request.enable_internet
            and not request.enable_gpu and not request.enable_tpu
            and list(request.competition_data_sources) == [COMPETITION]
            and not any((request.dataset_data_sources, request.kernel_data_sources,
                         request.model_data_sources))):
        raise ValueError("The outgoing request changed the owner, inputs or run settings")
    payload = request.text.encode("utf-8")
    expected = json.loads(raw)
    for cell in expected["cells"]:
        cell["source"] = "".join(cell["source"])
        if cell["cell_type"] == "code":
            cell["outputs"] = []
    if json.loads(payload) != expected:
        raise ValueError("The official client did not preserve the notebook's cells")
    return payload, {
        "release": selection["release"], "released_sha256": sha256(raw).hexdigest(),
        "released_bytes": len(raw), "upload_sha256": sha256(payload).hexdigest(),
        "upload_bytes": len(payload), "cells": len(expected["cells"]),
        "source_bytes": sum(len(c["source"].encode("utf-8")) for c in expected["cells"]),
        "kaggle_cli": version("kaggle"), "kaggle_sdk": version("kagglesdk"),
        "is_private": request.is_private, "enable_gpu": request.enable_gpu,
        "enable_tpu": request.enable_tpu, "enable_internet": request.enable_internet,
        "competition_sources": list(request.competition_data_sources),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("selection", type=Path, help="Receipt from stage.py")
    parser.add_argument("output", type=Path, help="Fresh directory for the wire notebook and report")
    args = parser.parse_args()
    receipt = json.loads(args.selection.read_bytes())
    selection = {"release": receipt["release"], "notebook": receipt["notebook"], "size": receipt["bytes"]}
    payload, report = capture(args.bundle, selection, receipt["kernel"].split("/")[0])
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "upload.ipynb").write_bytes(payload)
    (args.output / "serialization.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
