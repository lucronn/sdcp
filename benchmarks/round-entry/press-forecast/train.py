"""Fit a visual motion predictor, then fine-tune with and without proposed input."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np


SEED = 24319
INPUTS = "24d631202f4ce81ac338d96d353b7aa5f97df886b1abad5c2879179509f79aa7"
BATCH = 128
PRETRAIN = 6
REFINE = 4
MODELS = ("vision", "action")


def inputs(path):
    with np.load(path, allow_pickle=False) as saved:
        images, target, held, ms = (saved[k] for k in ("images", "target", "held", "ms"))
    n = len(images)
    if (images.shape != (n, 4, 20, 32) or target.shape != (n, 20, 32)
            or held.shape != (n,) or ms.shape != (n,)
            or any(a.dtype != np.uint8 for a in (images, target, held)) or ms.dtype != np.uint16):
        raise ValueError("Wrong shape or type in training pack")
    digest = sha256()
    for array in (images, target, held, ms):
        digest.update(array.tobytes())
    if digest.hexdigest() != INPUTS:
        raise ValueError("The training examples differ from the verified sixteen games")
    return images, target, held, ms


def planes(images, held, ms):
    """Channel-first inputs. A held key has already arrived. The proposal has not."""
    values = images.astype(np.float32)
    data = np.empty((len(values), 8, 20, 32), dtype=np.float32)
    data[:, 0] = (values[:, -1] - 128) / 128
    data[:, 1:4] = np.clip(np.diff(values, axis=1) / 32, -1, 1)
    data[:, 4] = np.minimum(1, np.abs(values[:, -1] - values[:, 0]) / 32)
    data[:, 5] = held[:, None, None]
    data[:, 6] = (ms == 100)[:, None, None]
    data[:, 7] = (ms > 100)[:, None, None]
    return data


def fit(archive, folder):
    import torch
    from torch import nn
    from safetensors.torch import save_file

    if (folder / "motion.safetensors").exists() or (folder / "fit.json").exists():
        raise FileExistsError("Choose a fresh output directory")
    images, target, held, ms = inputs(archive)
    folder.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(2)
    torch.manual_seed(SEED)
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    proposal = torch.from_numpy(planes(images, held, ms)).to(device)
    blind = proposal.clone()
    blind[:, 6:] = 0
    y = torch.from_numpy(target).to(device=device, dtype=torch.float32) / 32
    base = nn.Sequential(
        nn.Conv2d(8, 16, 3, padding=1), nn.LeakyReLU(0.1),
        nn.Conv2d(16, 16, 3, padding=1), nn.LeakyReLU(0.1),
        nn.Conv2d(16, 8, 3, padding=1), nn.LeakyReLU(0.1),
        nn.Conv2d(8, 1, 1), nn.Sigmoid(),
    ).to(device)
    nn.init.constant_(base[6].bias, -2)
    count = sum(p.numel() for p in base.parameters())
    assert count == 4657
    print("Training", len(images), "examples on", device, count, "parameters", flush=True)
    loss_curve = {}
    rng = torch.Generator().manual_seed(SEED)
    orders = [torch.randperm(len(images), generator=rng).to(device) for _ in range(PRETRAIN + REFINE)]
    learning_rates = dict(shared=0.002, vision=0.001, action=0.001)

    def train(name, model, data, schedule):
        optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rates[name], weight_decay=0.001)
        loss_curve[name] = []
        for epoch, indices in enumerate(schedule, 1):
            total = torch.zeros((), device=device)
            for batch in indices.split(BATCH):
                optimizer.zero_grad(set_to_none=True)
                prediction = model(data[batch])[:, 0]
                loss = nn.functional.mse_loss(prediction, y[batch])
                loss.backward()
                optimizer.step()
                total += loss.detach() * len(batch)
            mean = total.item() / len(indices)
            if not np.isfinite(mean):
                raise ValueError("Non-finite training loss")
            print(name, epoch, round(mean, 8), flush=True)
            loss_curve[name].append(mean)

    start = perf_counter()
    train("shared", base, blind, orders[:PRETRAIN])
    checks = torch.linspace(0, len(images)-1, 32, device=device).round().long()
    fitted = {}
    for name, data in zip(MODELS, (blind, proposal), strict=True):
        model = deepcopy(base)
        train(name, model, data, orders[PRETRAIN:])
        for key, tensor in model.state_dict().items():
            fitted[name + "." + key] = tensor.detach().cpu().contiguous()
        with torch.no_grad():
            fitted[name + ".checks"] = model.eval()(data[checks])[:, 0].cpu().contiguous()
    elapsed = perf_counter() - start
    filename = folder / "motion.safetensors"
    save_file(fitted, str(filename))
    card = dict(source=sha256(Path(__file__).read_bytes()).hexdigest(), arrays=INPUTS,
                examples=len(images), parameters_per_model=count, seed=SEED, batch=BATCH,
                optimizer="AdamW", learning_rates=learning_rates, weight_decay=0.001,
                loss_curve=loss_curve, elapsed_s=round(elapsed, 4), torch=str(torch.__version__),
                numpy=np.__version__, hardware=torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU",
                check_rows=checks.cpu().tolist(), weights=sha256(filename.read_bytes()).hexdigest())
    with (folder / "fit.json").open("x") as f:
        print(json.dumps(card, indent=2, allow_nan=False), file=f)
    print("Export complete", card["hardware"], card["elapsed_s"], card["weights"], flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    params = parser.parse_args()
    fit(params.data, params.output)
