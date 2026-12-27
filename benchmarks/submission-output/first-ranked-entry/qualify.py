"""Verify the selected notebook and rehearse a Kaggle code submission without sending it."""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version as installed_version
import json
from pathlib import Path
import shlex
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.competitions.types.competition_api_service import ApiCreateCodeSubmissionResponse

SAVES = Path(__file__).resolve().parents[1] / "kaggle-save"
sys.path.insert(0, str(SAVES))
from check_hosted import check
from stage import COMPETITION, METADATA, NAME, metadata
from sync_notebook import selected_release, verify


OUTPUT = "submission.parquet"


def read(path):
    return json.loads(path.read_bytes())


def verify_selection(bundle, selected, pin, owner):
    if any(selected[k] != pin[k] for k in ("release", "size", "notebook", "source", "url")):
        raise ValueError("The public release changed since this notebook was qualified")
    settings = read(bundle / METADATA)
    if settings != metadata(owner, selected):
        raise ValueError("The staged notebook is not the account's selected competition player")
    verify((bundle / NAME).read_bytes(), selected)
    return settings["id"]


def verify_hosted(report, expected, pin):
    if report != expected or report["status"] != "COMPLETE":
        raise ValueError("The version, notebook bytes, native helpers or ordinary-save output changed")
    if (report["version"] != pin["kaggle_version"] or report["release_notebook"] != pin["notebook"]
            or report["competition_sources"] != [COMPETITION] or not report["is_private"]):
        raise ValueError("The completed notebook does not belong to this release and competition")


def rehearse_request(api, kernel, version, digest):
    if type(version) is not int or version < 1:
        raise ValueError("A positive, pinned notebook version is required")
    owner, slug = kernel.split("/")
    description = f"SDCP {digest[:12]} v{version}"
    with patch.object(api, "build_kaggle_client") as build:
        service = build.return_value.__enter__.return_value.competitions.competition_api_client
        sent = service.create_code_submission
        sent.return_value = ApiCreateCodeSubmissionResponse()
        api.competition_submit_cli(file_name=OUTPUT, message=description, competition=COMPETITION,
                                   kernel=kernel, version=str(version), quiet=True)
        sent.assert_called_once()
        request, = sent.call_args.args
    expected = {"competitionName": COMPETITION, "kernelOwner": owner, "kernelSlug": slug,
                "kernelVersion": version, "fileName": OUTPUT, "submissionDescription": description}
    if json.loads(request.to_json()) != expected or request.method() != "POST":
        raise ValueError("The official client serialized a different code submission")
    endpoint = f"/api/v1/competitions/submissions/submit-notebook/{COMPETITION}"
    if request.endpoint() != endpoint:
        raise ValueError("The client chose a different submission endpoint")
    command = ["uvx", "--from", f"kaggle=={installed_version('kaggle')}", "kaggle",
               "competitions", "submit", COMPETITION, "-k", kernel, "-v", str(version),
               "-f", OUTPUT, "-m", description]
    return {"endpoint": endpoint, "method": request.method(), "filename": OUTPUT,
            "version": version, "description": description}, command


def qualify(api, bundle, evidence=SAVES / "packed-native"):
    pin = read(evidence / "selection.json")
    expected = read(evidence / "hosted.json")
    selected = selected_release(include_source=True)
    owner = api.get_config_value(api.CONFIG_NAME_USER)
    kernel = verify_selection(bundle, selected, pin, owner)
    candidates = api.competitions_list(search="Generalist Gaming Agent").competitions
    competition, = [c for c in candidates if c.url.rstrip("/").split("/")[-1] == COMPETITION]
    if not competition.user_has_entered or not competition.is_kernels_submissions_only:
        raise ValueError("Expected an entered, notebook-only competition")
    with TemporaryDirectory() as folder:
        report = check(api, bundle, pin["kaggle_version"], Path(folder), 0)
    verify_hosted(report, expected, pin)
    prepared, command = rehearse_request(api, kernel, report["version"], pin["notebook"])
    recent = api.competition_submissions(COMPETITION, page_size=100)
    allowed = api.competition_get_submission_limits(COMPETITION).num_allowed_now
    return {"checked_utc": datetime.now(timezone.utc).isoformat(), "competition": COMPETITION,
            "release": selected, "returned_notebook": report["returned_sha256"],
            "owner_matches": True, "notebook_status": report["status"], "code_cells": report["source_cells"],
            "compiled_helpers": len(report["compiled_helpers_in_output"]), "ordinary_save": report["output"],
            "competition_deadline_utc": competition.to_dict()["deadline"],
            "daily_limit": competition.max_daily_submissions, "available_at_check": allowed,
            "submissions_on_first_page": len(recent or []), "client_version": installed_version("kaggle"),
            "request": prepared, "submission_sent": False}, command


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bundle", type=Path, help="Local staging directory for the selected private Kaggle version")
    cli.add_argument("--evidence", type=Path, default=SAVES / "packed-native",
                     help="Directory with the selected release's selection.json and hosted.json")
    cli.add_argument("--report", type=Path, help="Write the account-redacted result as JSON")
    cli.add_argument("--print-command", action="store_true", help="Print the private submission command locally")
    args = cli.parse_args()
    api = KaggleApi()
    api.authenticate()
    report, command = qualify(api, args.bundle, args.evidence)
    serialized = json.dumps(report, indent=2) + "\n"
    if args.report:
        public = {key: value for key, value in report.items()
                  if key not in ("available_at_check", "submissions_on_first_page")}
        args.report.write_text(json.dumps(public, indent=2) + "\n")
    print(serialized, end="")
    if args.print_command:
        print(shlex.join(command))
