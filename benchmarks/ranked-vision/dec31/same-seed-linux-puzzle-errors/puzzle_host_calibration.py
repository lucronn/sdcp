"""Test whether Linux-to-GPU score differences transfer to new puzzle boards."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import fcntl
from fractions import Fraction
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
GPU = HERE.parent / "kaggle_ranked_vision/puzzle_routing/four_specialist_gpu"
sys.path.insert(0, str(GPU))
from build_four import CASE, PLAN, c, decode, jsonbytes
from grade_four import audit
from run_four import ARCHIVE
from three_reader_gpu.verify import capped


PREVIOUS = c.CAMPAIGN / "puzzle-and-tile-readers/warmed"
LINUX = c.JUDGE_ROOT / "three-reader-forecast"
STUDY = c.JUDGE_ROOT / "four-reader-host-calibration"
ARMS = ("v6", "four_specialists")
ACTIVE = {"NEW_SCRIPT", "INITIALIZING", "QUEUED", "RUNNING"}
PRIOR_ROUTES = {
    "mine": ("v5", "joint"),
    "flash": ("v5", "joint"),
    "parent": ("v5", "v5"),
    "tile": ("joint", "joint"),
}


def now():
    return datetime.now(timezone.utc).isoformat()


def estimates(linux_score, prior_offset):
    def clip(x):
        return min(Fraction(1), max(Fraction(0), x))

    return {"linux": linux_score, "half_offset": clip(linux_score + prior_offset / 2),
            "full_offset": clip(linux_score + prior_offset)}


def prior_reading(pack, pair, arm, seconds, fps):
    row = pair["arms"][arm]
    if seconds == pair["seconds"]:
        return row["raw"], {"seconds": seconds, "source": "audited endpoint"}
    if not 0 < seconds < pair["seconds"]:
        raise ValueError("The target exceeds the recorded game clock")
    path = f"episodes/{pair['game']}/attempt-{pair['attempt']}/{arm}/readings.jsonl"
    with pack.extractfile(path) as stream:
        readings = [json.loads(line) for line in stream]
    cutoff = seconds * fps
    preceding = [r for r in readings if 0 < r["frame"] <= cutoff and r["metric_valid"]]
    if not preceding or preceding[-1]["frame"] < cutoff - fps or readings[-1]["frame"] <= cutoff:
        raise ValueError(f"Missing score observations around the {seconds}s cutoff in {path}")
    if any(r["best_aggregation"] != "max" for r in preceding):
        raise ValueError("The truncated score does not use the registered peak aggregation")
    return preceding[-1]["best_value"], {"seconds": seconds, "last_valid_frame": preceding[-1]["frame"],
                                         "source": path}


def historical_scores(target):
    prior = c.read(PREVIOUS / PLAN)
    settled = c.read(LINUX / "settlement.json")
    if (not settled["prospective"] or settled["forecast"] != c.digest(LINUX / "forecast.json")
            or settled["kaggle_audit"] != c.digest(PREVIOUS / "hosted-audit.json")
            or c.read(LINUX / "forecast.json")["linux_audit"] != c.digest(LINUX / "linux-audit.json")
            or any(prior[k] != target[k] for k in ("games", "fps", "grid_frames", "organizer_sdk_lock"))):
        raise ValueError("The historical pair differs in evidence, clock, fixtures or scoring rules")
    rows = {p["pair"]: {} for p in target["host"]}
    sources = {}
    for host, folder, audit_file, archive in (
            ("linux", LINUX, "linux-audit.json", LINUX / "three-readers-gpu-evidence.tar.gz"),
            ("kaggle", PREVIOUS, "hosted-audit.json", PREVIOUS / "download/three-readers-gpu-evidence.tar.gz")):
        report = c.read(folder / audit_file)
        c.require(archive, report["archive_sha256"])
        if report["sources"] != prior["player_builds"]:
            raise ValueError("A prior audit used different player sources")
        sources[host] = {"audit": c.digest(folder / audit_file), "archive": report["archive_sha256"],
                         "players": report["sources"]}
        pairs = {p["game"]: p for p in report["pairs"]}
        with tarfile.open(archive, "r:gz") as pack:
            for p in target["host"]:
                old = pairs[p["game"]]
                if old["seed"] == p["seed"]:
                    raise ValueError("A held-out board repeats a source seed")
                spec = target["games"][p["game"]]["spec"]["scoring"]
                for arm, predecessor in zip(ARMS, PRIOR_ROUTES[p["route"]], strict=True):
                    evidence = rows[p["pair"]].setdefault(arm, {"prior_arm": predecessor, "prior_seed": old["seed"]})
                    if evidence["prior_seed"] != old["seed"]:
                        raise ValueError("The earlier Linux and GPU trials used different boards")
                    raw, witness = prior_reading(pack, old, predecessor, p["seconds"], target["fps"])
                    evidence[host] = dict(raw=raw, capped=str(capped(raw, spec)), **witness)
    for players in rows.values():
        for e in players.values():
            linux = Fraction(e["linux"]["capped"])
            offset = Fraction(e["kaggle"]["capped"]) - linux
            e["offset"] = str(offset)
            e["previous_board_forecasts"] = {k: str(v) for k, v in estimates(linux, offset).items()}
    return sources, rows


def registration():
    sealed = STUDY / "registration.json"
    if sealed.exists():
        return c.read(sealed)
    plan = c.read(CASE / PLAN)
    request = c.read(CASE / "private-request.json")
    build = c.read(CASE / "build.json")
    if (build["plan_sha256"] != c.digest(CASE / PLAN) or request["notebook_sha256"] != build["practice_notebook"]
            or any((CASE / p).exists() for p in ("hosted-audit.json", "download/collection.json", "download/" + ARCHIVE))):
        raise ValueError("A held-out forecast requires the original numbered run before its results are available")
    sources, offsets = historical_scores(plan)
    record = dict(sealed_utc=now(), numbered=f"{request['kernel']}/{request['version']}",
                  target_notebook=build["practice_notebook"], target_registration=build["plan_sha256"],
                  players=build["players"], source=sources, schedules=plan["host"], board_forecasts=offsets,
                  rule="Use the change in capped practice score from controlled Linux to warmed Kaggle on one "
                       "earlier same-title board with the corresponding camera route and clock. Test the direct "
                       "Linux estimate, half that offset and the full offset, clipping to [0,1]. First use the "
                       "earlier Linux board as the base, then use actual same-seed Linux play with the exact new "
                       "players. Grade each seed and arm, average within title, then give each title equal "
                       "weight. Report signed paired order including ties in each panel. Half offset is the "
                       "registered challenger. Full offset is a sensitivity check.",
                  scope="Four previously observed titles. New held-out seeds. Earlier and target notebooks have "
                        "corresponding active routes with different complete sources. Community references.")
    c.seal(sealed, record)
    return record


def status(matched=False):
    from kaggle_session import login, retry_expired_login

    record = registration()
    forecast = STUDY / ("matched-forecasts.json" if matched else "registration.json")
    witness = STUDY / ("status-after-matched-forecast.json" if matched else "status-after-registration.json")
    frozen_sha = c.digest(forecast)
    if not witness.exists():
        api = login()
        state = retry_expired_login(api, api.kernels_status, record["numbered"]).status.name
        fields = dict(checked_utc=now(), numbered=record["numbered"], state=state, registration=c.digest(STUDY / "registration.json"))
        if matched:
            fields["forecast"] = frozen_sha
        c.seal(witness, fields)
    saved = c.read(witness)
    if saved["numbered"] != record["numbered"] or saved["forecast" if matched else "registration"] != frozen_sha:
        raise ValueError("The state witness belongs to a different forecast or numbered rehearsal")
    return saved


def stage():
    registered = registration()
    payload = STUDY / "payload"
    if not payload.exists():
        with TemporaryDirectory(dir=STUDY) as scratch:
            folder = Path(scratch) / "payload"
            folder.mkdir()
            build = decode(folder)
            plan = c.read(folder / PLAN)
            if build["plan_sha256"] != registered["target_registration"] or build["players"] != registered["players"]:
                raise ValueError("Staging a different four-specialist rehearsal")
            (folder / PLAN).write_bytes(jsonbytes(dict(plan, smoke=plan["host"])))
            folder.rename(payload)
    source_plan = c.read(CASE / PLAN)
    built = c.read(CASE / "build.json")
    for name, sha in built["files"].items():
        if name != PLAN:
            c.require(payload / name, sha)
    if c.read(payload / PLAN) != dict(source_plan, smoke=source_plan["host"]):
        raise ValueError("The controlled schedule differs from the hosted rehearsal")
    return c.digest(payload / PLAN)


def matched_predictions(history, report, registered):
    plan = c.read(CASE / PLAN)
    if (report["sources"] != registered["players"] or report["registration"] != stage()
            or report["model"]["transport"] != "controlled_http"
            or not report["model"]["platform"].startswith("Linux-") or "x86_64" not in report["model"]["platform"]
            or [{k: p[k] for k in expected} for p, expected in zip(report["pairs"], plan["host"], strict=True)] != plan["host"]):
        raise ValueError("The fresh Linux scores differ in player, host, schedule or clock")
    forecasts = {}
    for p in report["pairs"]:
        scores = {}
        for name, arm in p["arms"].items():
            linux = Fraction(arm["capped"])
            if linux != capped(arm["raw"], plan["games"][p["game"]]["spec"]["scoring"]):
                raise ValueError("The Linux arm's normalized score differs from its raw reading")
            scores[name] = {k: str(v) for k, v in estimates(linux, Fraction(history[p["pair"]][name]["offset"])).items()}
        forecasts[p["pair"]] = scores
    return forecasts


def grade_linux(path):
    report = audit(path, controlled=True, full_clock_control=True)
    registered = registration()
    predictions = matched_predictions(registered["board_forecasts"], report, registered)
    c.seal(STUDY / "linux-audit.json", report)
    forecast = STUDY / "matched-forecasts.json"
    c.seal(forecast, dict(sealed_utc=c.read(forecast)["sealed_utc"] if forecast.exists() else now(),
                          linux_audit=c.digest(STUDY / "linux-audit.json"),
                          registration=c.digest(STUDY / "registration.json"), predictions=predictions))
    return predictions


def summarize(schedule, forecasts, actual):
    errors = defaultdict(lambda: defaultdict(list))
    ordering = defaultdict(list)
    rows = []
    for p in schedule:
        key, game = p["pair"], p["game"]
        target = {name: Fraction(actual[key][name]) for name in ARMS}
        forecast = forecasts[key]
        modes = ("linux", "half_offset", "full_offset")
        by_mode = {}
        for mode in modes:
            values = {name: Fraction(forecast[name][mode]) for name in ARMS}
            if any(not 0 <= v <= 1 for v in (*target.values(), *values.values())):
                raise ValueError("Expected bounded practice scores")
            absolute = {a: abs(values[a] - target[a]) for a in ARMS}
            errors[mode][game].extend(absolute.values())
            gain = values[ARMS[1]] - values[ARMS[0]]
            result_gain = target[ARMS[1]] - target[ARMS[0]]
            agrees = (gain > 0) - (gain < 0) == (result_gain > 0) - (result_gain < 0)
            ordering[mode].append(agrees)
            by_mode[mode] = dict(predicted={k: str(v) for k, v in values.items()},
                                 absolute_errors={k: str(v) for k, v in absolute.items()}, order_agrees=agrees)
        rows.append(dict(pair=key, game=game, seed=p["seed"], seconds=p["seconds"],
                         observed={k: str(v) for k, v in target.items()}, models=by_mode))
    means = {m: {g: sum(v) / len(v) for g, v in groups.items()} for m, groups in errors.items()}
    return dict(pairs=rows, title_balanced_mae={m: str(sum(v.values()) / len(v)) for m, v in means.items()},
                by_title_mae={m: {g: str(x) for g, x in v.items()} for m, v in means.items()},
                correct_orders={m: sum(v) for m, v in ordering.items()})


def settle(matched):
    registered = registration()
    source = c.read(CASE / "hosted-audit.json")
    completion = c.read(CASE / "download/collection.json")
    witness = c.read(STUDY / "status-after-registration.json")
    if (completion["status"] != "COMPLETE" or completion["numbered"] != registered["numbered"]
            or source["numbered"] != registered["numbered"] or source["sources"] != registered["players"]
            or source["registration"] != registered["target_registration"] or source["model"]["transport"] != "flashnext_gpu"
            or source["archive_sha256"] != completion["files"][ARCHIVE]
            or witness["registration"] != c.digest(STUDY / "registration.json") or witness["numbered"] != registered["numbered"]
            or [{k: p[k] for k in s} for p, s in zip(source["pairs"], registered["schedules"], strict=True)] != registered["schedules"]):
        raise ValueError("The completed GPU archive differs from the frozen target")
    actual = {p["pair"]: {name: v["capped"] for name, v in p["arms"].items()} for p in source["pairs"]}
    if matched:
        forecast = c.read(STUDY / "matched-forecasts.json")
        matched_witness = c.read(STUDY / "status-after-matched-forecast.json")
        if (matched_witness["numbered"] != registered["numbered"] or matched_witness["forecast"] != c.digest(STUDY / "matched-forecasts.json")
                or matched_witness["checked_utc"] < forecast["sealed_utc"]):
            raise ValueError("The state check does not follow the same-seed Linux forecast")
        saved = c.read(STUDY / "linux-audit.json")
        forecasts = matched_predictions(registered["board_forecasts"], saved, registered)
        if (forecast["registration"] != witness["registration"] or forecast["linux_audit"] != c.digest(STUDY / "linux-audit.json")
                or forecasts != forecast["predictions"]):
            raise ValueError("The matched forecast cannot be rebuilt from its Linux evidence")
    else:
        forecasts = {p: {a: e["previous_board_forecasts"] for a, e in arms.items()} for p, arms in registered["board_forecasts"].items()}
    result = dict(registration=witness["registration"], numbered=registered["numbered"],
                  gpu_audit=c.digest(CASE / "hosted-audit.json"), registered_while_active=witness["state"] in ACTIVE,
                  base_scores="same-seed Linux" if matched else "previous-board Linux",
                  **summarize(registered["schedules"], forecasts, actual))
    if matched:
        result.update(linux_audit=c.digest(STUDY / "linux-audit.json"), forecasts_sealed_utc=forecast["sealed_utc"],
                      matched_forecasts_witnessed_while_active=matched_witness["state"] in ACTIVE,
                      state_after_matched_forecast=matched_witness["state"])
    c.seal(STUDY / ("matched-errors.json" if matched else "previous-board-errors.json"), result)
    return result["title_balanced_mae"]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    for action in ("register", "status", "matched-status", "stage", "score-prior", "score-matched"):
        sub.add_parser(action)
    sub.add_parser("grade-linux").add_argument("archive", type=Path)
    args = cli.parse_args()
    STUDY.mkdir(parents=True, exist_ok=True)
    with (STUDY / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.command == "grade-linux":
            result = grade_linux(args.archive)
        elif args.command.startswith("score-"):
            result = settle(args.command == "score-matched")
        elif args.command == "matched-status":
            result = status(matched=True)
        else:
            result = {"register": registration, "status": status, "stage": stage}[args.command]()
        print(result.get("sealed_utc", result) if isinstance(result, dict) else result)
