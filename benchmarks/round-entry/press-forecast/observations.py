"""Rebuild one observed forecast target per history and physical command."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

import numpy as np
from PIL import Image, features, __version__ as pillow_version


PANELS = {
    "one-key": "9ee5299063a44e25a61d2ce91606779d6c844bbdea5483739bd3d89f109abbb9",
    "score-feedback": "f154c7ccc338b4a56acb2eb59dc48faaab668c76e836bdcf668b24f62927e05f",
    "paired-controls/transfer": "f0e0551717edca4df956c612cd6c8f051951d2a3aa5f1f8622f881d1f8be582c",
    "restart-phrases/transfer": "4e76b012c948bf884642410923fbfb42f6f0516bd2c56cff60fed5beec2522d2",
}
TEST_PANEL = "restart-phrases/transfer"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, data):
    with path.open("x") as f:
        print(json.dumps(data, indent=2, allow_nan=False), file=f)


def partitions(study):
    train, test = {}, {}
    seen = set()
    for panel, pin in PANELS.items():
        source = study / panel
        assert digest(source / "summary.json") == pin
        summary = json.loads((source / "summary.json").read_bytes())
        assert digest(source / "registration.json") == summary["registration"]
        plan = json.loads((source / "registration.json").read_bytes())
        assert set(plan["names"]) == set(summary["games"]) == set(plan["games"])
        group = test if panel == TEST_PANEL else train
        for name in plan["names"]:
            assert name not in seen and name.isalnum()
            seen.add(name)
            game = plan["games"][name]
            assert game["game"] == name and game["seconds"] == 60 and game["viewport"] == [640, 400]
            group[name] = (source / "games" / name, summary["games"][name]["result"], game)
    assert len(train) == 16 and len(test) == 12
    return train, test


def reduce_image(blob):
    with Image.open(BytesIO(blob)) as picture:
        if picture.format != "JPEG" or picture.size != (640, 400):
            raise ValueError("Expected a complete 640 by 400 camera JPEG")
        small = picture.convert("L").resize((32, 20), Image.Resampling.BOX)
        return np.asarray(small)


def archive_data(reader, path, card):
    """Read the existing canonical archive in order, keeping the JPEGs of one game in RAM."""
    assert digest(path) == card["archive"]["sha256"] and path.stat().st_size == card["archive"]["bytes"]
    actors = card["players"]
    assert len(actors) == card["archive"]["roles"]
    files, images = {}, {}
    with tarfile.open(reader.regular(path), "r|xz") as archive:
        for role in sorted(actors):
            for name in reader.files:
                data = reader.take(archive, role + "/" + name)
                assert sha256(data).hexdigest() == actors[role]["evidence"][name]
                files[role, name] = data
        index = reader.index(actors, lambda role, name: files[role, name])
        assert len(index) == card["archive"]["pictures"]
        for name in sorted(index):
            blob = reader.take(archive, "pictures/" + name)
            reader.check_jpeg(name, blob)
            images[name[:-4]] = blob
        assert archive.next() is None
    return files, images


def duration(action):
    params = action["params"]
    if action["tool"] == "skip" and params == {}:
        return 0
    if action["tool"] != "press_key" or params.get("key") != "Space" or set(params) - {"key", "hold_ms"}:
        raise ValueError("Unsupported one-button action")
    ms = params.get("hold_ms", 100)
    if type(ms) is not int or ms < 100 or ms > 10000 or ms % 50:
        raise ValueError("Unexpected press duration")
    return ms


def checked_history(role, files, receipt, delivery):
    turns = files[role, "turns.jsonl"].splitlines()
    logs = files[role, "camera-requests.jsonl"].splitlines()
    pictures = json.loads(files[role, "pictures.json"])
    assert len(turns) == len(logs) == len(pictures) == 299
    history = sha256()
    previous = pressed = None
    rows = []
    for idx, (line, raw, view) in enumerate(zip(turns, logs, pictures, strict=True), 1):
        step, request = json.loads(line), json.loads(raw)
        frame = idx * 4
        assert frame == step["frame"] == view["frame"] == request["frame"]
        assert view["seconds"] == step["seconds"] == frame / 20
        assert step["fps"] == 20 and step["grid_frames"] == 4 and 0 <= step["relay_ms"] < 200
        fields = request["fields"]
        assert fields["last_action"] == step["previous"]
        obs = dict(fields, frame=frame, held=view["held"])
        receipt(obs, previous)
        pressed = delivery(obs, previous, pressed)
        keys = []
        for tick, (timestamp, key) in zip(range(frame-3, frame+1), view["recent"], strict=True):
            assert timestamp == tick / 20
            keys.append(key)
            history.update(bytes.fromhex(key))
        assert keys[-1] == view["image"] == step["image_sha256"]
        held = bool(pressed)
        history.update(bytes([held]))
        ms = duration(step)
        assert not (ms and held)
        rows.append((frame, history.digest(), tuple(keys), held, ms))
        history.update(ms.to_bytes(2, "big"))
        previous = step
    return rows


def windows(study, source, *, collect_timing=False):
    folder, pin, game = source
    assert digest(folder / "result.json") == pin
    card = json.loads((folder / "result.json").read_bytes())
    assert card["game"] == game["game"] and set(card["players"]) == set(game["order"])
    reader = run_path(str(study / "one-key/evidence.py"))["Recordings"](study.parent)
    receipt = run_path(str(study.parent / "independent-circuit/grade.py"))["receipt"]
    delivery = run_path(str(study / "one-key/regrade.py"))["delivery"]
    files, images = archive_data(reader, folder / "pictures.tar.xz", card)
    pixels = {key: reduce_image(blob) for key, blob in images.items()}
    examples, by_history, samples = {}, {}, []
    for role, score in sorted(card["players"].items()):
        assert score["seed"] == game["seed"]
        assert (score["steps"], score["pictures"], score["receipts"]) == (299, 1196, 298)
        rows = checked_history(role, files, receipt, delivery)
        assert Counter("press_key" if r[-1] else "skip" for r in rows) == score["calls"]
        for i, (frame, history, keys, held, ms) in enumerate(rows[:-2]):
            # Pixels are sampled just before the new command reaches the game.
            start, finish = (rows[j][2][-1] for j in (i+1, i+2))
            key = (history, ms)
            sample = (keys, held, ms, start, finish)
            if key in examples:
                assert examples[key] == sample, "Outcomes changed despite matching histories"
            else:
                indices = by_history.setdefault((frame, history), [])
                indices.append(len(examples))
                examples[key] = sample
            if collect_timing and role == "periodic" and i % 15 == 0:
                samples.append(([images[k] for k in keys], held, ms))

    x, y, held, action = [], [], [], []
    for keys, state, ms, start, finish in examples.values():
        x.append([pixels[k] for k in keys])
        difference = np.abs(pixels[finish].astype(np.int16) - pixels[start])
        y.append(np.minimum(32, difference))
        held.append(state)
        action.append(ms)
    arrays = dict(images=np.array(x, dtype=np.uint8), target=np.array(y, dtype=np.uint8),
                  held=np.array(held, dtype=np.uint8), ms=np.array(action, dtype=np.uint16))
    pairs = [dict(frame=f, rows=idx) for (f, _), idx in by_history.items() if len(idx) > 1]
    roles = len(card["players"])
    report = dict(result=pin, archive=card["archive"]["sha256"], roles=roles,
                  steps=299*roles, incomplete=2*roles, duplicates=297*roles-len(x),
                  examples=len(x), pairs=pairs)
    return arrays, report, samples


def prepare(study, output):
    train, _ = partitions(study)
    output.mkdir(parents=True, exist_ok=True)
    groups, ledger = [], {}
    for title, source in train.items():
        arrays, summary, _ = windows(study, source)
        groups.append(arrays)
        ledger[title] = summary
        print(title, len(arrays["ms"]), flush=True)
    # Give the trainer only the pictures, held state, proposals and change targets.
    archive = output / "train.npz"
    with archive.open("xb") as handle:
        np.savez_compressed(handle, **{k: np.concatenate([g[k] for g in groups]) for k in groups[0]})
    receipt = dict(inputs=digest(archive), source=digest(Path(__file__)), games=ledger,
                   pillow=pillow_version, jpeg=features.version_codec("jpg"), numpy=np.__version__)
    save(output / "examples.json", receipt)
    print("Training inputs", receipt["inputs"], sum(g["examples"] for g in ledger.values()))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Keep evidence assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path, help="round-entry directory in the progress repository")
    cli.add_argument("output", type=Path)
    options = cli.parse_args()
    prepare(options.study.resolve(), options.output.resolve())
