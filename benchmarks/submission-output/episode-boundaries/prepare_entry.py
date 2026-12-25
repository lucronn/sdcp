"""Verify the selected hosted notebook and construct a Kaggle code-entry request offline."""
from argparse import ArgumentParser
from contextlib import nullcontext
from importlib.metadata import version
import json
from pathlib import Path
import sys
from unittest.mock import Mock, patch

from kaggle.api.kaggle_api_extended import KaggleApi

from rehearse import verify_notebooks
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kaggle-save"))
from run_save import check_output
from stage import COMPETITION, METADATA, NAME, metadata, selected_release, verify


def prepare(bundle, hosted, selection):
    settings = json.loads((bundle / METADATA).read_bytes())
    owner, slug = settings["id"].split("/")
    if settings != metadata(owner, selection):
        raise ValueError("Kaggle upload settings and current selection disagree")
    release = bundle / NAME
    verify(release.read_bytes(), selection)
    receipt = verify_notebooks(release, hosted / "returned.ipynb", hosted / "hosted.json")
    saved = hosted / "submission.parquet"
    if (receipt["competition_sources"] != [COMPETITION] or receipt["enable_internet"]
            or not receipt["is_private"] or receipt["output"] != check_output(saved)):
        raise ValueError("Hosted settings or saved file differ from the verified private version")
    number = receipt["version"]
    if type(number) is not int or number < 1:
        raise ValueError("Missing hosted notebook version")
    message = f'SDCP {selection["release"]} ({selection["notebook"][:12]})'
    transport = Mock()
    method = transport.competitions.competition_api_client.create_code_submission
    api = KaggleApi()
    with patch.object(api, "build_kaggle_client", return_value=nullcontext(transport)):
        api.competition_submit_code(saved.name, message, COMPETITION, settings["id"], number, quiet=True)
    method.assert_called_once()
    payload = json.loads(method.call_args.args[0].to_json())
    expected = dict(competitionName=COMPETITION, kernelOwner=owner, kernelSlug=slug,
                    kernelVersion=number, fileName=saved.name, submissionDescription=message)
    if payload != expected:
        raise ValueError("The Kaggle client serialized different competition or notebook fields")
    return {"release": selection["release"], "release_sha256": receipt["release_notebook"],
            "returned_sha256": receipt["returned_sha256"], "kaggle_cli": version("kaggle"),
            "saved_output_bytes": receipt["output"]["bytes"], "request": payload,
            "command": ["kaggle", "competitions", "submit", COMPETITION, "-k", settings["id"],
                        "-v", str(number), "-f", saved.name, "-m", message]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("bundle", type=Path)
    cli.add_argument("hosted", type=Path)
    cli.add_argument("plan", type=Path)
    args = cli.parse_args()
    result = prepare(args.bundle, args.hosted, selected_release())
    with args.plan.open("x") as output:
        output.write(json.dumps(result, indent=2) + "\n")
    print("Built offline code-entry request for", result["release"], "version", result["request"]["kernelVersion"])
