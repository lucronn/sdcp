"""Apply the new status evidence to the existing restart forecast and score it separately."""

import argparse
from datetime import datetime, timezone
import importlib.util
from pathlib import Path

from mine_status_transfer import LINUX, ORIGINAL, OUTPUT, digest, read, require, save_once


SOURCE = Path(__file__).resolve()
old_module = importlib.util.spec_from_file_location("original_mine_forecast", SOURCE.parent / "mine_restart_forecast/study.py")
original = importlib.util.module_from_spec(old_module)
old_module.loader.exec_module(original)


def checked_pair(pair, lanes, hz, stride):
    if pair["game"] != "fair_mines":
        return pair
    updated = {}
    for name, row in pair["arms"].items():
        lane = lanes[pair["seed"], name, pair["attempt"]]
        tail = lane["final"]
        counts = dict(confirmed_recoveries=0, confirmed_early=0, unresolved=len(row["unattributed_clear_transitions"]))
        for old_click, measured in zip(row["restarts"], lane["clicks"], strict=True):
            if any(old_click[key] != val for key, val in measured["old"].items()):
                raise ValueError("The original restart receipt did not reproduce")
            event = measured["fitted"]
            corroborated = all(w["state"] == event["prior"]["phase"] for w in old_click["same_board_state_samples"])
            if event["outcome"] == "unresolved" or not corroborated:
                counts["unresolved"] += 1
            elif event["outcome"] == "terminal_recovery":
                counts["confirmed_recoveries"] += 1
            elif event["outcome"] == "early_reset":
                counts["confirmed_early"] += 1
        with_labels = row | counts
        if name == original.PARENT:
            saved = row["terminal_tail"]
            ledger = saved["terminal_score"]
            if (tail["frame"], tail["jpeg"]) != (saved["frame"], saved["jpeg"]):
                raise ValueError("The last decision changed")
            persisted = (tail["frame"] == pair["seconds"] * hz - stride and tail["identical_last_21"] == hz + 1
                         and tail["label"] == "loss" and ledger["frame"] >= tail["frame"] and ledger["state"] == "terminal")
            with_labels["terminal_tail"] = saved | {"persistent": persisted}
        updated[name] = with_labels
    return pair | {"arms": updated}


def freeze():
    archive = read(LINUX / "forecast.json")
    audit = read(require(LINUX / "linux-audit.json", archive["linux_audit"]))
    comparison = read(OUTPUT / "linux.json")
    require(OUTPUT / "model.json", comparison["fitted_model"])
    plan = read(require(ORIGINAL / "registration.json", read(LINUX / "registration.json")["hosted_plan"]))
    if comparison["archive"] != archive["archive"] or plan["fps"] != 20 or plan["grid_frames"] != 4:
        raise ValueError("New labels belong to a different archive or clock")
    lanes = {(r["seed"], r["arm"], r["attempt"]): r for r in comparison["episodes"]}
    predictions = []
    for pair, frozen in zip(audit["pairs"], archive["predictions"], strict=True):
        score_rule = plan["games"][pair["game"]]["spec"]["scoring"]
        if original.predict(pair, score_rule) != frozen:
            raise ValueError("Original forecast failed to reproduce")
        predictions.append(original.predict(checked_pair(pair, lanes, plan["fps"], plan["grid_frames"]), score_rule))
    path = OUTPUT / "shadow-forecast.json"
    if not path.exists() and any((ORIGINAL / name).exists() for name in ("hosted-audit.json", "download/collection.json")):
        raise ValueError("The held-out result already exists")
    result = dict(sealed_utc=read(path)["sealed_utc"] if path.exists() else datetime.now(timezone.utc).isoformat(),
                  original=digest(LINUX / "forecast.json"), original_code=digest(Path(original.__file__)),
                  new_labels=digest(OUTPUT / "linux.json"), calibration=digest(OUTPUT / "model.json"),
                  source=digest(SOURCE), predictions=predictions,
                  scope="Prospective prediction of the existing warm private practice trial only. "
                        "The changed reader was developed after inspecting the Linux loss.")
    save_once(path, result)
    return result


def witness():
    forecast_path = OUTPUT / "shadow-forecast.json"
    number, state = None, "awaiting numbered request"
    if (ORIGINAL / "private-request.json").exists():
        from kaggle_session import login, retry_expired_login
        req = read(ORIGINAL / "private-request.json")
        number = f"{req['kernel']}/{req['version']}"
        api = login()
        state = retry_expired_login(api, api.kernels_status, number).status.name
    else:
        if not (ORIGINAL / "latest-capacity-rejection-attempt.json").exists():
            raise ValueError("No queued private rehearsal is identified")
    path = OUTPUT / "status-after-forecast.json"
    result = dict(checked_utc=datetime.now(timezone.utc).isoformat(), forecast=digest(forecast_path),
                  state=state, numbered=number)
    if not path.exists():
        save_once(path, result)
    saved = read(path)
    if saved["forecast"] != result["forecast"] or saved["checked_utc"] < read(forecast_path)["sealed_utc"]:
        raise ValueError("The saved status witness does not follow the forecast")
    return saved


def settle():
    forecast = freeze()
    when = read(OUTPUT / "status-after-forecast.json")
    collection, gpu = read(ORIGINAL / "download/collection.json"), read(ORIGINAL / "hosted-audit.json")
    if (collection["status"] != "COMPLETE" or gpu["numbered"] != collection["numbered"]
            or when["numbered"] not in (None, collection["numbered"]) or when["forecast"] != digest(OUTPUT / "shadow-forecast.json")
            or gpu["sources"] != read(LINUX / "linux-audit.json")["sources"]
            or gpu["registration"] != digest(ORIGINAL / "registration.json")
            or gpu["archive_sha256"] != collection["files"]["mine-restart-gpu-evidence.tar.gz"]):
        raise ValueError("Completed GPU rehearsal differs from the witnessed archive or players")
    observed = [original.evaluate(p, a) for p, a in zip(forecast["predictions"], gpu["pairs"], strict=True)]
    result = dict(numbered=collection["numbered"], prospective=when["state"] in original.ACTIVE | {"awaiting numbered request"},
                  forecast=when["forecast"], gpu_audit=digest(ORIGINAL / "hosted-audit.json"), pairs=observed)
    save_once(OUTPUT / "gpu-forecast-errors.json", result)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "witness", "settle"))
    command = cli.parse_args().command
    result = {"freeze": freeze, "witness": witness, "settle": settle}[command]()
    print(result.get("sealed_utc", result.get("state", result.get("numbered"))))
