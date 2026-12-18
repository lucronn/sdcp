"""Measure both catalog builders on the saved organizer messages, keeping the same inputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
import tarfile
from time import thread_time_ns


def module(name, path):
    spec = spec_from_file_location(name, path)
    loaded = module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def wire(message):
    return message.SerializeToString(deterministic=True)


def cases(archive, original):
    with tarfile.open(archive) as sources:
        for item in sorted(sources.getmembers(), key=lambda i: int(Path(i.name).stem)):
            raw = sources.extractfile(item).read()
            message = original.proto.KaggleEvaluationRequest.FromString(raw)
            assert (
                message.name == "predict"
                and len(message.args) == 1
                and not message.kwargs
            )
            data = original.serialization.deserialize(message.args[0])
            obs, tools = data["observation"], data["tools"]
            assert (
                obs["frame"] == int(Path(item.name).stem)
                and wire(original.stock(obs, tools)) == raw
            )
            yield raw, obs, tools


def controls(candidate, old, tools):
    from copy import deepcopy
    from io import BytesIO
    import math

    build = candidate.RequestBuilder().build
    checked = {}
    variant = deepcopy(tools)

    def equal(label, observation, catalog):
        raw = wire(old.stock(observation, catalog))
        assert wire(build(observation, catalog)) == raw, label
        checked[label] = sha256(raw).hexdigest()

    for label, obs in [
        ("empty map", {}),
        ("no pictures", {"frame": 4}),
        (
            "ordinary and empty strips",
            {"image": b"x", "frames": [(0.25, b"y")], "history": []},
        ),
        ("signed zero and empty JPEG", {"frames": [(-0.0, b"")], "image": b""}),
        ("NaN and infinity", {"history": [(math.nan, b"x"), (math.inf, b"y")]}),
        ("list of lists", {"frames": [[0.2, b"a"]]}),
        ("tuple as strip", {"history": ((0.2, b"b"),)}),
        ("different timestamp types", {"frames": [(True, b"x"), (1, b"y")]}),
        (
            "unfamiliar image and nested field",
            {"image": BytesIO(b"abc"), "extra": [{"now": None}]},
        ),
        ("other observation carrier", (("old", True),)),
    ]:
        equal(label, obs, tools)
    a = {"image": b"first", "frames": [(0.2, b"first")], "history": []}
    retained = build(a, variant)
    previous = wire(retained)
    a["frames"].append((0.4, b"next"))
    variant[0]["description"] += " changed"
    equal("edited image list and catalog", a, variant)
    assert wire(retained) == previous
    retained.ClearField("args")
    equal("independent returned messages", a, variant)
    equal("unusual catalog", a, tuple(variant))
    for label, obs in [
        ("invalid map key", {1: b"?"}),
        ("unsupported value", {"history": object()}),
    ]:
        errors = []
        for f in (old.stock, build):
            try:
                f(obs, tools)
            except Exception as exc:
                errors.append((type(exc).__name__, str(exc)))
        assert len(errors) == 2 and errors[0] == errors[1]
        checked[label] = errors[0][0]

    def concurrent(i):
        cat = deepcopy(tools)
        cat[0]["description"] += str(i % 5)
        obs = {"image": bytes([i]), "history": [(i / 20, bytes([i]))]}
        actual = wire(build(obs, cat))
        assert actual == wire(old.stock(obs, cat))
        return sha256(actual).hexdigest()

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert len(set(pool.map(concurrent, range(48)))) == 48
    return checked


def run(kit, prior, archives, dest):
    sys.path.insert(0, str(kit))
    import practice_tool_catalog as candidate

    old = module("previous_catalog", prior)
    rows = []
    all_inputs = {}
    for archive in archives:
        host = archive.name.split("-")[0]
        values = list(cases(archive, old))
        all_inputs[host] = [
            {
                "frame": obs["frame"],
                "length": len(raw),
                "wire_sha256": sha256(raw).hexdigest(),
            }
            for raw, obs, _ in values
        ]
        for repeat in range(9):
            for label, builder in (
                (("old", old), ("new", candidate))
                if repeat % 2 == 0
                else (("new", candidate), ("old", old))
            ):
                build = builder.RequestBuilder().build
                times = []
                for raw, obs, tools in values:
                    start = thread_time_ns()
                    message = build(obs, tools)
                    elapsed = thread_time_ns() - start
                    assert wire(message) == raw
                    times.append(elapsed)
                    del message
                rows.append(
                    dict(archive=host, repeat=repeat, builder=label, thread_ns=times)
                )
    checks = controls(candidate, old, values[0][2])
    out = dict(
        inputs=all_inputs,
        controls=checks,
        concurrent=48,
        timing=rows,
        prior_sha256=sha256(prior.read_bytes()).hexdigest(),
        candidate_sha256=sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
    )
    dest.write_text(json.dumps(out, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("official", "previous", "mac_archive", "linux_archive", "output"):
        p.add_argument(key, type=Path)
    a = p.parse_args()
    run(a.official, a.previous, [a.mac_archive, a.linux_archive], a.output)
