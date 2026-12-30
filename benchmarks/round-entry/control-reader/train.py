"""Train a small instruction reader on generated data. Run on a CPU or in Colab."""
import hashlib
import json
from pathlib import Path
import random
import re
from time import perf_counter
from urllib.request import urlopen

import numpy as np


MODEL = "google/bert_uncased_L-2_H-128_A-2"
REVISION = "30b0a37ccaaa32f332884b96992754e246e48c5f"
FILES = {
    "model.safetensors": "7fb69ad9f6866d8983183c930e33828f326470bf6ad8bbb2ad4ed957a92e9414",
    "config.json": "508e1f01aae55d73355cbdd82609be2f43ba5a0d3428837adbe56cf8391f8b39",
    "vocab.txt": "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
}
SEED = 22019
CONTEXT = 64
RANK = 8
THRESHOLD = 0.90


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(items):
    raw = json.dumps(items, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(raw).hexdigest()


def base_files(directory, download):
    directory.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = directory / name
        if not path.exists() and download:
            url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
            with urlopen(url, timeout=45) as response:
                data = response.read(20_000_000)
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Download mismatch for {name}")
            with path.open("xb") as f:
                f.write(data)
        if digest(path) != expected:
            raise ValueError(f"Wrong base model file {name}")


def normalized(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def examples():
    """Generate matched positive and negative controls without consulting evaluation data."""
    rng = random.Random(SEED)
    openings = (
        "To begin a round, {verb} {key}", "{verb} {key} to start a round",
        "{verb} {key} to get the game going", "Start playing with {key}",
        "To start playing, {verb} {key}", "A tap on {key} begins the game",
        "Begin with {key}", "{key} gets you started", "Start the game by pressing {key}",
        "To get started, {verb} {key}", "{key} starts a run", "Use {key} to begin play",
        "{verb} {key} to play", "Start a game with a tap of {key}",
        "When ready, {verb} {key} to begin", "Launch the game with {key}",
    )
    events = (
        "after the round ends", "when you lose", "on game over", "after a loss",
        "when the game ends", "at the game over screen", "if you die",
        "once your run is over", "after dying", "when the round is over",
        "when you run out of lives", "once the game is over", "after game over",
    )
    repeats = (
        "{event}, {verb} {again} again", "{verb} {again} again {event}",
        "{verb} {again} to play another game {event}", "hit {again} once more {event}",
        "{event}, give {again} another tap", "{verb} {again} to try again",
        "{verb} {again} for a fresh round {event}", "{event}, restart with {again}",
        "{event}, use {again} to play again", "{verb} {again} to restart",
        "{event}, one more press of {again} starts a new run",
        "a second tap on {again} restarts the game {event}",
        "{event}, tap {again} for another go", "retry by pressing {again} {event}",
    )
    positives, negatives = {}, {}

    def remember(group, text):
        text = text[0].upper() + text[1:] + "."
        group.setdefault(normalized(text), text)

    for i in range(4000):
        verb = rng.choice(("press", "hit", "tap", "push"))
        key = rng.choice(("Space", "Space", "the Space key", "Spacebar", "the space bar"))
        opening = rng.choice(openings).format(verb=verb, key=key)
        event = rng.choice(events)
        again = rng.choice(("it", "it", key, "Space", "the same key", "the same button"))
        second = rng.choice(repeats)
        repeat = second.format(event=event, again=again, verb=rng.choice((verb, "press", "tap")))
        join = rng.choice((". ", ", then ", " and ", ". ", ", and ", " — "))
        line = opening + join + repeat
        remember(positives, line)
        wrong = rng.choice(("Enter", "Tab", "Esc", "Shift", "Z", "the down arrow", "R", "the mouse"))
        extra = rng.choice(("pause", "jump", "quit", "change level", "open settings",
                            "save", "fire", "open the menu", "switch modes"))
        condition = rng.choice(("only if the light is green", "only on the left", "when the bonus is lit",
                                "unless a warning appears", "if you have a ticket", "after three seconds",
                                "only with a high score", "once the gate opens", "if you have enough points"))
        neg = i % 10
        if neg < 3:
            bad = opening + join + second.format(event=event, again=wrong, verb=verb)
        elif neg == 3:
            bad = opening + join + f"{verb} {again} again to {extra} {event}"
        elif neg == 4:
            bad = opening + join + f"do not {repeat}"
        elif neg == 5:
            bad = line + " " + condition
        elif neg == 6:
            bad = line + f". Press {wrong} to {extra}"
        elif neg == 7:
            bad = opening + join + f"{event} check your final score"
        elif neg == 8:
            bad = f"Use {key} to {extra}" + join + repeat
        else:
            bad = rng.choice((opening, repeat, line + f". Twice more to {extra}"))
        remember(negatives, bad)
    assert not positives.keys() & negatives.keys()
    train, development = [], []
    for label, group in enumerate((negatives, positives)):
        items = list(group.values())
        rng.shuffle(items)
        assert len(items) >= 2048
        train.extend((s, label) for s in items[:1920])
        development.extend((s, label) for s in items[1920:2048])
    rng.shuffle(train)
    rng.shuffle(development)
    return train, development


def tokenizer(path):
    from tokenizers import BertWordPieceTokenizer

    return BertWordPieceTokenizer(str(path), lowercase=True)


def tokenize(reader, text):
    if not isinstance(text, str) or not text.isprintable() or not text.strip() or len(text) > 512:
        return None
    ids = reader.encode(text).ids
    if len(ids) <= 2 or len(ids) > CONTEXT or 100 in ids:
        return None
    return ids


def write_json(path, value):
    with path.open("x") as handle:
        print(json.dumps(value, indent=2, allow_nan=False), file=handle)


def fit(folder):
    import torch
    import transformers
    from safetensors.torch import load_file, save_file
    from torch import nn
    from transformers import BertConfig, BertModel

    base = folder / "base"
    base_files(base, download=True)
    train, development = examples()
    print("Training rows", len(train), "development", len(development), flush=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(2)
    torch.manual_seed(SEED)
    if device.type == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = False
    config = BertConfig.from_json_file(str(base / "config.json"))
    config._attn_implementation = "eager"
    model = BertModel(config, add_pooling_layer=False)
    prefix = "bert."
    weights = {
        k.removeprefix(prefix): v
        for k, v in load_file(str(base / "model.safetensors")).items()
        if k.startswith(("bert.embeddings.", "bert.encoder."))
    }
    model.load_state_dict(weights, strict=True)
    model.requires_grad_(False)
    model.eval()
    frozen = sum(p.numel() for p in model.parameters())

    class AttentionUpdate(nn.Module):
        def __init__(self, original):
            super().__init__()
            self.original = original
            self.down = nn.Linear(128, RANK, bias=False)
            self.up = nn.Linear(RANK, 128, bias=False)
            nn.init.zeros_(self.up.weight)

        def forward(self, hidden):
            return self.original(hidden) + self.up(self.down(hidden))

    attention = model.encoder.layer[-1].attention.self
    attention.query = AttentionUpdate(attention.query)
    attention.value = AttentionUpdate(attention.value)
    head = nn.Linear(256, 1)
    tensors = dict(
        q_down=attention.query.down.weight, q_up=attention.query.up.weight,
        v_down=attention.value.down.weight, v_up=attention.value.up.weight,
        weight=head.weight, bias=head.bias,
    )
    model.to(device)
    head.to(device)
    count = sum(p.numel() for p in tensors.values())
    assert count == 4353
    assert all(p.requires_grad and p.device.type == device.type for p in tensors.values())
    reader = tokenizer(base / "vocab.txt")

    def batch_data(pairs):
        encoded = [tokenize(reader, line) for line, _ in pairs]
        assert all(encoded), "Generated training input exceeds the supported range"
        width = max(map(len, encoded))
        tokens = [ids + [0]*(width-len(ids)) for ids in encoded]
        labels = [float(label) for _, label in pairs]
        return torch.tensor(tokens, device=device), torch.tensor(labels, device=device)

    def predict(tokens):
        valid = tokens.ne(0)
        states = model(input_ids=tokens, attention_mask=valid).last_hidden_state
        mean = (states * valid.unsqueeze(-1)).sum(1) / valid.sum(1, keepdim=True)
        return head(torch.cat((states[:, 0], mean), dim=-1)).squeeze(-1)

    tx, ty = batch_data(train)
    dx, dy = batch_data(development)
    optimizer = torch.optim.AdamW(tensors.values(), lr=0.003, weight_decay=0.005)
    loss_fn = nn.BCEWithLogitsLoss()
    begin = perf_counter()
    log = []
    for epoch in range(8):
        for indices in torch.randperm(len(tx), device=device).split(64):
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(predict(tx[indices]), ty[indices])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(list(tensors.values()), 1.0)
            optimizer.step()
        with torch.no_grad():
            prob = torch.cat([predict(x).sigmoid() for x in dx.split(64)])
            calls = prob >= THRESHOLD
            correct = int((calls == dy.bool()).sum().item())
            wrong_yes = int((calls & ~dy.bool()).sum().item())
        row = dict(epoch=epoch+1, correct=correct, false_accepts=wrong_yes)
        print(row, flush=True)
        log.append(row)
    elapsed = perf_counter() - begin
    exported = {k: v.detach().cpu().contiguous() for k, v in tensors.items()}
    assert all(torch.isfinite(v).all().item() for v in exported.values())
    assert all(exported[k].abs().max().item() > 0 for k in ("q_up", "v_up"))
    out = folder / "reader.safetensors"
    save_file(exported, str(out))
    card = dict(
        model=MODEL, revision=REVISION, files=FILES, seed=SEED, max_tokens=CONTEXT,
        threshold=THRESHOLD, rank=RANK, frozen=frozen, trainable=count,
        apparatus=torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        torch=str(torch.__version__), transformers=transformers.__version__,
        training=dict(count=len(train), sha256=encode(train)),
        development=dict(count=len(development), sha256=encode(development)),
        results=log, elapsed_s=round(elapsed, 4), adapter=digest(out),
        checks=prob.detach().cpu().tolist(),
    )
    write_json(folder / "training.json", card)
    print("Exported", count, "parameters in", out.stat().st_size, "bytes", card["adapter"], flush=True)


if __name__ == "__main__":
    import os

    target = Path(os.getenv("SDCP_TRAIN_DIR", "sdcp-reader"))
    target.mkdir(parents=True, exist_ok=True)
    if (target / "training.json").exists() or (target / "reader.safetensors").exists():
        raise FileExistsError("Use a fresh training directory")
    print("Preparing the pinned compact encoder", flush=True)
    fit(target)
