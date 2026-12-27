"""python -B measure.py ORIGINAL_INSTALL TRIAL_INSTALL RECORDING [RECORDING ...]"""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import thread_time_ns
from unittest.mock import patch

from PIL.JpegImagePlugin import JpegImageFile


def readers(folder):
    sys.path.insert(0, str(folder.resolve()))
    for name in ("cave_practice", "cave_excavation"):
        sys.modules.pop(name, None)
    from cave_practice import BuildReadback
    from cave_excavation import DigReadback
    return BuildReadback, DigReadback


def replay(folder):
    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(data).hexdigest() != key:
            raise ValueError(f"Changed JPEG {key}")
        return data

    pictures = json.loads((folder / "pictures.json").read_bytes())
    with (folder / "turns.jsonl").open() as lines:
        for picture, line in zip(pictures, lines, strict=True):
            turn = json.loads(line)
            frame, now, key = turn["frame"], turn["seconds"], turn["image_sha256"]
            recent = picture["recent"][-2:]
            if ((picture["frame"], picture["seconds"], picture["image"]) != (frame, now, key)
                    or len(recent) != 2 or recent[-1] != [now, key]):
                raise ValueError(f"Camera mismatch at frame {frame}")
            frames = [(t, jpeg(k)) for t, k in recent]
            packet = dict(frame=frame, elapsed_s=now, image=frames[-1][1], frames=frames,
                          last_action=turn["previous"], held=picture["held"],
                          grid_frames=turn["grid_frames"], fps=turn["fps"])
            yield packet, dict(tool=turn["tool"], params=turn["params"])


def observe(types, turns, trial, audit=None):
    build, dig = types
    builds, digs = build(), dig()
    events = []
    start = thread_time_ns()
    for packet, reply in turns:
        if trial:
            result = builds.read_turn(packet, reply, digs)
        else:
            screen, orders = builds.read_picture(packet, reply)
            result = screen, orders, digs.observe(packet, reply, screen)
        events.append(result)
        if audit:
            audit(packet, result[0])
    elapsed = thread_time_ns() - start
    return elapsed, (events, builds.image_reads, digs.summary())


def count_reads(types, turns, trial):
    import jpeg_rows

    calls, methods = [], Counter()
    current, battle, history = Counter(), Counter(), Counter()

    def instrument(obj, name):
        fn = getattr(obj, name)

        def read(*args, **kwargs):
            if name == "load":
                # Header-only opens never consume a tile.
                jpeg = args[0].fp.getvalue() if args[0].tile else None
            else:
                jpeg = args[1] if name == "decode" else args[0]
            result = fn(*args, **kwargs)
            if jpeg is not None and result is not None:
                methods[name] += 1
                calls.append(jpeg)
            return result
        return read

    def tally(packet, screen):
        if any(jpeg not in (packet["image"], packet["frames"][0][1]) for jpeg in calls):
            raise ValueError(f"Unexpected JPEG at frame {packet['frame']}")
        n = calls.count(packet["image"])
        current[n] += 1
        if screen == "battle":
            battle[n] += 1
        history[len(calls) - n] += 1
        calls.clear()

    with ExitStack() as stack:
        for obj, name in ((jpeg_rows, "read_bands"), (jpeg_rows, "read_rows"), (jpeg_rows, "read_frame"),
                          (jpeg_rows.SampledRowPlan, "decode"), (JpegImageFile, "load")):
            stack.enter_context(patch.object(obj, name, instrument(obj, name)))
        _, output = observe(types, turns, trial, tally)
    return output, dict(current=sum(n * count for n, count in current.items()),
                        full_decodes=methods["load"] + methods["read_frame"],
                        history=sum(n * count for n, count in history.items()), methods=methods,
                        current_per_turn=current, battle_per_turn=battle, history_per_turn=history)


def measure(folder, versions):
    turns = list(replay(folder))
    expected, before = count_reads(versions["original"], turns, False)
    actual, after = count_reads(versions["trial"], turns, True)
    if not turns or actual != expected:
        raise ValueError(f"Missing or different observer evidence in {folder}")
    pairs = []
    for i in range(6):
        order = list(versions) if i % 2 == 0 else list(reversed(versions))
        cpu = {}
        for name in order:
            elapsed, output = observe(versions[name], turns, name == "trial")
            if output != expected:
                raise ValueError(f"{name} changed observer evidence on pair {i + 1}")
            cpu[name] = elapsed
        pairs.append(dict(first=order[0], cpu_ns=cpu, saved_percent=100 * (1 - cpu["trial"] / cpu["original"])))
    events, modes, digs = expected
    hashes = {name: sha256((folder / name).read_bytes()).hexdigest() for name in ("pictures.json", "turns.jsonl")}
    hashes["events"] = sha256(json.dumps(events, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return dict(recording="/".join(folder.parts[-3:]), turns=len(turns), sha256=hashes,
                scenes=Counter(scene for scene, _, _ in events), image_reads=modes, digs=digs,
                builds=Counter(key for _, orders, _ in events for key in orders),
                original=before, trial=after, pairs=pairs,
                median_paired_cpu_saved_percent=median(p["saved_percent"] for p in pairs))


if __name__ == "__main__":
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    original, trial, *folders = map(Path, sys.argv[1:])
    versions = dict(original=readers(original), trial=readers(trial))
    print(json.dumps([measure(folder, versions) for folder in folders], indent=2))
