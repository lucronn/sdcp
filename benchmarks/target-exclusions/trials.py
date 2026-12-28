"""Compare exclusion clauses on verified target pictures or a fresh ordered-pair draw."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from math import ceil, dist
from multiprocessing import get_context
from pathlib import Path
from random import Random
import sys


PARENT = "aed52b7748489191d4bcdafab4c85e35f71b2f87e7722a3ee3314375e419e84f"
ARCHIVE = "d2972248dc7591efd5505213b68974d33d8545fc1d987d341a5d53bc77e0a788"
GENERATOR = "df317028c0ceb9fa71d9f946725650028326137ac9843a1ad1aa5b91163fcef8"
SEED = 79425873893519
VERBS = ("Click", "Shoot", "Hit")
PROHIBITIONS = ("Avoid", "Ignore", "Never shoot", "Do not click")


def paired(trials, archive):
    """Reconstruct the original RNG stream, including all unrequested distractors."""
    rng = Random(SEED)
    for i, size in enumerate(trials.SIZES):
        for j, color in enumerate(trials.COLORS):
            episode = archive["episodes"][i * len(trials.COLORS) + j]
            seed = rng.getrandbits(63)
            positive = f"{VERBS[(i + j) % 3]} the {color} targets."
            if (episode["seed"] != seed or episode["brief"] != positive
                    or tuple(episode["size"]) != size or len(episode["windows"]) != trials.WINDOWS):
                raise ValueError("Archived episodes differ from the published generator")
            local = Random(seed)
            for k, reference in enumerate(episode["windows"]):
                travel = local.uniform(.5, .85) if k % 3 == 0 else local.uniform(1.25, 2.4)
                sprites = trials.scene(local, size, color, travel)
                forbidden = next(name for name in sprites if name != color)
                yield size, color, forbidden, sprites, positive, reference, seed, k


def fresh(trials, seed):
    rng = Random(seed)
    for size in trials.SIZES:
        pairs = list(permutations(trials.COLORS, 2))
        rng.shuffle(pairs)
        for color, forbidden in pairs:
            case_seed = rng.getrandbits(63)
            local = Random(case_seed)
            sprites = trials.scene(local, size, color, local.uniform(.5, 2.4))
            if forbidden not in sprites:
                # Relabel an existing track to preserve the generator's separation.
                other = next(name for name in sprites if name != color)
                sprites[forbidden] = sprites.pop(other)
            positive = f"{local.choice(VERBS)} the {color} targets."
            yield size, color, forbidden, sprites, positive, None, case_seed, 0


def instructions(index, positive, forbidden, controls, archived):
    if archived:
        return positive + f" Avoid the {forbidden} targets.", controls
    verb = PROHIBITIONS[index % len(PROHIBITIONS)]
    negative = f"{verb} the {forbidden} targets."
    order = index // len(PROHIBITIONS) % 4
    return ((positive + " " + negative, controls),
            (negative + " " + positive, controls),
            (positive, negative + " " + controls),
            (positive, controls + " " + negative))[order]


def measure(trials, channel, cases):
    previous = None
    for index, (size, color, forbidden, sprites, positive, reference, seed, k) in enumerate(cases):
        pictures = [trials.render(sprites, size, color, t, visible=t < 7) for t in range(8)]
        if reference is not None:
            expected = reference["shot"]["images"] + reference["expired"]["images"]
            if [sha256(jpeg).hexdigest() for jpeg in pictures] != expected:
                raise ValueError(f"JPEG mismatch at paired window {index}")
        brief, controls = instructions(index, positive, forbidden, trials.CONTROLS, reference is not None)
        frame = 8 * k + trials.GRID
        shot = trials.decide(channel, size, brief, controls, frame, pictures[:4], previous if k else None)
        previous = trials.decide(channel, size, brief, controls, frame + trials.GRID, pictures[4:], shot)
        radius, track = sprites[color]
        other_radius, other_track = sprites[forbidden]
        click = shot["tool"] == "click"
        hit = (click and not shot["late"] and shot["params"].get("button", "left") == "left"
               and dist(shot["pointer"], track[-1]) <= radius)
        forbidden_hit = click and dist(shot["pointer"], other_track[-1]) <= other_radius
        yield dict(seed=seed, size=size, target=color, forbidden=forbidden, brief=brief, controls=controls,
                   radius=radius, track=track, forbidden_radius=other_radius, forbidden_track=other_track,
                   hit=hit, forbidden_hit=forbidden_hit, shot=shot, expired=previous)


def summarize(rows, archived):
    replies = [row[key] for row in rows for key in ("shot", "expired")]
    times = sorted(reply["ns"] for reply in replies)
    clicks = sum(row["shot"]["tool"] == "click" for row in rows)
    hits = sum(row["hit"] for row in rows)
    forbidden = sum(row["forbidden_hit"] for row in rows)
    expired = sum(row["expired"]["tool"] == "click" for row in rows)
    late = sum(reply["late"] for reply in replies)
    errors = sum(reply["tool"] not in ("click", "skip") or
                 reply["params"].get("button", "left") != "left" for reply in replies)
    pairs = Counter((tuple(r["size"]), r["target"], r["forbidden"]) for r in rows)
    if (len(rows) != (144 if archived else 168) or (not archived and len(pairs) != 168)
            or any(target == forbidden_color for _, target, forbidden_color in pairs)):
        raise ValueError("Incomplete color coverage")
    minimum = 144 if archived else 160
    return dict(windows=len(rows), decisions=len(replies), verified_jpegs=8 * len(rows) if archived else 0,
                clicks=clicks, hits=hits, hit_rate=hits / len(rows), missed_clicks=clicks - hits,
                abstentions=sum(row["shot"]["tool"] == "skip" for row in rows),
                forbidden_hits=forbidden, expired_clicks=expired, late=late, unexpected=errors,
                latency_ms={p: times[ceil(p * len(times) / 100) - 1] / 1e6 for p in (50, 95, 99, 100)},
                passed=hits >= minimum and not (forbidden or expired or late or errors))


def run(args):
    source = args.generator.resolve()
    if source.is_dir():
        source = source / "target_trials.py"
    if sha256(source.read_bytes()).hexdigest() != GENERATOR:
        raise ValueError("Unexpected target generator")
    sys.path.insert(0, str(source.parent))
    import target_trials as trials

    if Path(trials.__file__).resolve() != source:
        raise ValueError("Wrong target module imported")
    build, kit = args.build.resolve(), args.kit.resolve()
    receipt = json.loads((build / "build.json").read_bytes())
    modules = build / "modules"
    if (trials.digest(build / "sdcp-contest.ipynb") != receipt["notebook"]
            or {p.name: trials.digest(p) for p in modules.glob("*.py")} != receipt["files"]):
        raise ValueError("Notebook or module digest mismatch")
    sdk = {name: trials.digest(kit / "gga" / name) for name in ("protocol.py", "inputs.py", "lockstep.py")}
    if args.archive:
        data = args.archive.read_bytes()
        if sha256(data).hexdigest() != ARCHIVE:
            raise ValueError("Unexpected reference target recording")
        archive = json.loads(data)
        if (archive["notebook"] != PARENT or archive["seed"] != SEED or archive["referee"] != GENERATOR
                or archive["sdk"] != sdk or archive["controls"] != trials.CONTROLS):
            raise ValueError("Archive and current inputs differ")
        cases = paired(trials, archive)
    else:
        cases = fresh(trials, args.fresh)
    context = get_context("spawn")
    channel, remote = context.Pipe()
    player = context.Process(target=trials.participant, args=(remote, modules, kit))
    player.start()
    remote.close()
    try:
        rows = list(measure(trials, channel, cases))
        channel.send(None)
    finally:
        channel.close()
        player.join(timeout=5)
        if player.is_alive():
            player.terminate()
            player.join()
    if player.exitcode:
        raise RuntimeError("Participant exited unexpectedly")
    return dict(notebook=receipt["notebook"], seed=SEED if args.archive else args.fresh,
                archive=ARCHIVE if args.archive else None, generator=GENERATOR, referee=trials.digest(Path(__file__)),
                python=sys.version.split()[0], pillow=trials.pillow_version, sdk=sdk, fps=trials.FPS,
                delay=trials.GRID, summary=summarize(rows, bool(args.archive)), windows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "generator", "output"):
        cli.add_argument(name, type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--archive", type=Path, help="Issue 362 targets.json with original frame hashes")
    mode.add_argument("--fresh", type=int, metavar="SEED", help="Seed drawn after freezing the candidate")
    args = cli.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out:
        try:
            result = run(args)
        except Exception as exc:
            print(json.dumps(dict(error=type(exc).__name__, message=str(exc))), file=out)
            raise
        print(json.dumps(result, separators=(",", ":")), file=out)
    print(json.dumps(result["summary"]))
