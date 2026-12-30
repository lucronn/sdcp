"""Offline CPU version of the two trained motion predictors."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from safetensors.numpy import load_file

from observations import reduce_image
from train import INPUTS, MODELS, inputs, planes


LAYERS = (("0", 16, 8, 3), ("2", 16, 16, 3), ("4", 8, 16, 3), ("6", 1, 8, 1))


def parameters(folder):
    card = json.loads((folder / "fit.json").read_bytes())
    path = folder / "motion.safetensors"
    program = Path(__file__).with_name("train.py")
    if (card["arrays"] != INPUTS or sha256(path.read_bytes()).hexdigest() != card["weights"]
            or sha256(program.read_bytes()).hexdigest() != card["source"]):
        raise ValueError("Incompatible motion model or training program")
    contents = load_file(path)
    models = {}
    for name in MODELS:
        expected = {"checks": (32, 20, 32)}
        for index, out, channels, size in LAYERS:
            expected[index + ".weight"] = (out, channels, size, size)
            expected[index + ".bias"] = (out,)
        model = {}
        for key, shape in expected.items():
            value = contents.pop(name + "." + key)
            if value.shape != shape or value.dtype != np.float32 or not np.isfinite(value).all():
                raise ValueError("Invalid exported layer " + key)
            model[key] = value
        models[name] = model
    if contents:
        raise ValueError("Unexpected tensors in motion model")
    return models, card


def predict(model, features):
    """Use one row per cell to match the training runtime’s spatial convolutions."""
    x = features
    batch = len(x)
    for index, out, channels, size in LAYERS:
        if size == 3:
            padded = np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1)))
            patches = sliding_window_view(padded, (3, 3), axis=(2, 3))
            cells = patches.transpose(0, 2, 3, 1, 4, 5).reshape(-1, channels * 9)
        else:
            cells = x.transpose(0, 2, 3, 1).reshape(-1, channels)
        conv = cells @ model[index + ".weight"].reshape(out, -1).T + model[index + ".bias"]
        if size == 1:
            return 1 / (1 + np.exp(-conv.reshape(batch, 20, 32)))
        x = np.maximum(conv, 0.1 * conv).reshape(batch, 20, 32, out).transpose(0, 3, 1, 2)


def check_export(models, card, training):
    images, _, held, ms = inputs(training)
    ids = np.array(card["check_rows"])
    assert len(np.unique(ids)) == 32 and np.all((ids >= 0) & (ids < len(images)))
    errors = {}
    for name in MODELS:
        actions = ms[ids] if name == "action" else np.zeros_like(ms[ids])
        data = planes(images[ids], held[ids], actions)
        result = predict(models[name], data)
        errors[name] = float(np.max(np.abs(result - models[name]["checks"])))
        if not errors[name] < 0.0001:
            raise ValueError("Predictions disagree with training runtime")
    return errors


def single(model, jpegs, held, ms):
    if len(jpegs) != 4 or type(held) is not bool or type(ms) is not int:
        raise ValueError("Need four pictures, a key state and a command")
    if (ms and held) or (ms != 0 and not (100 <= ms <= 10000 and ms % 50 == 0)):
        raise ValueError("Invalid key interval")
    images = np.stack([reduce_image(blob) for blob in jpegs])
    x = planes(images[None], np.array([held]), np.array([ms]))
    return predict(model, x)[0]
