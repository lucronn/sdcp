"""Check the earlier frozen motion predictors on the four live comparisons."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import numpy as np


HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / "press-forecast"
LOCK = "d7572979994026f3e3723dd07f7ec6de7e8e50c43d00e13fc70ffa8a97fba956"
REGISTRATION = "304326afaaef5ca4989b98f4d7fb88e547e3101402c9ecb7e4058b2b7b825f2e"


def verified(path, pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def measure(name, game, result, models):
    import evaluate
    import observations
    import train

    # Use the old evaluator's canonical names in a temporary directory.
    source = HERE / "episodes/games" / name
    card = verified(source / "capture.json", result["capture"])
    assert card["registration"] == REGISTRATION and card["archive"] == result["archive"]
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        copyfile(source / "capture.json", folder / "result.json")
        copyfile(source / "pictures.tar.xz", folder / "pictures.tar.xz")
        data, report, _ = observations.windows(HERE.parent, (folder, result["capture"], game))

    # Run the exact same predictors on the same inputs. Never pass an outcome
    # to either network. Both know which key is currently held.
    x = train.planes(data["images"], data["held"], data["ms"])
    predictions = {"still": np.zeros_like(x[:, 4]), "recent": x[:, 4]}
    predictions["action"] = evaluate.predict_batches(models["action"], x)
    x[:, 6:] = 0
    predictions["vision"] = evaluate.predict_batches(models["vision"], x)
    target = data["target"].astype(np.float32) / 32
    moving = target.any(axis=(1, 2))
    report["moving"] = int(moving.sum())
    report["mse"] = {}
    for method, predicted in predictions.items():
        errors = evaluate.errors(predicted, target)
        assert np.isfinite(errors).all()
        report["mse"][method] = dict(all=float(errors.mean()),
                                      moving=float(errors[moving].mean()) if moving.any() else None)

    pairs = report["pairs"]
    assert len(pairs) <= 1
    for pair in pairs:
        # Prefix identity covers every JPEG, held state and prior physical input.
        assert pair["frame"] == result["comparison"]["first_difference"]
        assert pair["frame"] + 4 <= result["comparison"]["matched_pictures"]
        checked = evaluate.compare_pair(pair, data, target, predictions, name, {})
        i, j = pair["rows"]
        extra = float(target[i].sum() - target[j].sum())
        length = int(data["ms"][i]) - int(data["ms"][j])
        checked["more_motion_for_longer_press"] = None if not extra else extra * length > 0
        pair.update(checked)
    return report


def main():
    lock = verified(MODEL / "freeze.json", LOCK)
    for name, pin in lock["source"].items():
        assert sha256((MODEL / name).read_bytes()).hexdigest() == pin
    assert verified(MODEL / "fit.json", lock["fit"])["weights"] == lock["weights"]
    sys.path.insert(0, str(MODEL))
    import forecast
    import observations

    models, card = forecast.parameters(MODEL)
    errors = forecast.check_export(models, card, MODEL / "train.npz")
    train, test = observations.partitions(HERE.parent)
    plan = verified(HERE / "registration.json", REGISTRATION)
    summary = json.loads((HERE / "episodes/summary.json").read_bytes())
    assert summary["registration"] == REGISTRATION and summary["names"] == plan["names"]
    assert set(plan["names"]).isdisjoint(set(train) | set(test))
    games = {n: measure(n, plan["games"][n], summary["games"][n], models) for n in plan["names"]}
    means = {key: float(np.mean([g["mse"][key]["all"] for g in games.values()]))
             for key in ("still", "recent", "vision", "action")}
    return dict(model=LOCK, registration=REGISTRATION, export_errors=errors, games=games, mean_by_game=means)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    print(json.dumps(main(), indent=2, allow_nan=False))
