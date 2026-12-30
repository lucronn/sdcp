"""Run the exported two-layer classifier on CPU, without a training framework or network."""
import json

import numpy as np
from safetensors.numpy import load_file
from scipy.special import expit, ndtr, softmax

from train import CONTEXT, FILES, MODEL, RANK, REVISION, THRESHOLD, base_files, digest, encode, examples, tokenize, tokenizer


def normalize(x, layer, weights):
    centered = x - x.mean(axis=-1, keepdims=True)
    variance = (centered ** 2).mean(axis=-1, keepdims=True)
    scale = weights[layer + ".weight"]
    return centered / np.sqrt(variance + 1e-12) * scale + weights[layer + ".bias"]


class Reader:
    def __init__(self, base, fitted):
        base_files(base, download=False)
        self.card = json.loads((fitted / "training.json").read_bytes())
        file = fitted / "reader.safetensors"
        expected = dict(model=MODEL, revision=REVISION, files=FILES, rank=RANK, threshold=THRESHOLD,
                        max_tokens=CONTEXT, adapter=digest(file))
        if any(self.card.get(k) != v for k, v in expected.items()):
            raise ValueError("Incompatible base or adapter")
        self.encoder = tokenizer(base / "vocab.txt")
        self.weights = load_file(base / "model.safetensors")
        self.delta = load_file(file)
        shapes = dict(q_down=(RANK, 128), q_up=(128, RANK), v_down=(RANK, 128),
                      v_up=(128, RANK), weight=(1, 256), bias=(1,))
        if shapes != {k: v.shape for k, v in self.delta.items()}:
            raise ValueError("Invalid adapter dimensions")
        if any(x.dtype != np.float32 or not np.isfinite(x).all() for x in self.delta.values()):
            raise ValueError("Invalid adapter values")

    def block(self, layer, states):
        prefix = f"bert.encoder.layer.{layer}."
        weights = self.weights

        def project(x, label):
            return x @ weights[prefix + label + ".weight"].T + weights[prefix + label + ".bias"]

        def attention(name):
            x = project(states, "attention.self." + name)
            if layer == 1 and name in ("query", "value"):
                low = states @ self.delta[name[0] + "_down"].T
                x += low @ self.delta[name[0] + "_up"].T
            return x.reshape(len(x), 2, 64).transpose(1, 0, 2)

        query = attention("query")
        key = attention("key")
        value = attention("value")
        probs = softmax(query @ key.transpose(0, 2, 1) / 8.0, axis=-1)
        context = (probs @ value).transpose(1, 0, 2).reshape(len(states), 128)
        residual = states + project(context, "attention.output.dense")
        mixed = normalize(residual, prefix + "attention.output.LayerNorm", weights)
        hidden = project(mixed, "intermediate.dense")
        output = project(hidden * ndtr(hidden), "output.dense")
        return normalize(mixed + output, prefix + "output.LayerNorm", weights)

    def predict(self, text):
        ids = tokenize(self.encoder, text)
        if ids is None:
            return None
        prefix = "bert.embeddings."
        hidden = self.weights[prefix + "word_embeddings.weight"][ids]
        hidden += self.weights[prefix + "token_type_embeddings.weight"][0]
        hidden += self.weights[prefix + "position_embeddings.weight"][:len(ids)]
        hidden = normalize(hidden, prefix + "LayerNorm", self.weights)
        for i in range(2):
            hidden = self.block(i, hidden)
        pooled = np.concatenate((hidden[0], hidden.mean(axis=0)))
        return float(expit((self.delta["weight"] @ pooled + self.delta["bias"])[0]))

    def check_export(self):
        train, development = examples()
        for part, items in (("training", train), ("development", development)):
            assert self.card[part] == dict(count=len(items), sha256=encode(items))
        for case in (None, "", "  ", "Press\nSpace", "Start " * 80, "X"*520):
            assert self.predict(case) is None
        expected = np.array(self.card["checks"], dtype=float)
        measured = np.array([self.predict(s) for s, _ in development])
        assert expected.shape == measured.shape == (256,)
        worst = float(np.abs(measured - expected).max())
        assert worst < 0.001 and np.all((expected >= THRESHOLD) == (measured >= THRESHOLD))
        return worst
