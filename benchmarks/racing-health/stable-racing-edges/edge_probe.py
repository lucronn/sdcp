"""Compare both planners on the original five recorded inputs without altering the game."""

import importlib.util
import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageChops, JpegImagePlugin

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "shorter-sideways-driver"


def read(path):
    return json.loads(path.read_bytes())


def load_trial(player):
    spec = importlib.util.spec_from_file_location(
        "solid_edge_trial", player / "agent.py"
    )
    trial = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = trial
    spec.loader.exec_module(trial)
    return trial


def filtered(module, mask):
    packed = mask.convert("1", dither=Image.Dither.NONE).tobytes()
    return Image.frombytes(
        "1", mask.size, module.solid_contact_pixels(packed, *mask.size)
    ).convert("L")


def audit(root, baseline, candidate, kit):
    sys.path.insert(0, str(PREVIOUS))
    from edge_sensitivity import capture

    sys.path[:0] = [str(baseline), str(kit)]
    import agent

    ids = read(HERE / "builds.json")
    for source, role in ((baseline, "release"), (candidate, "trial")):
        assert (
            sha256((source / "agent.py").read_bytes()).hexdigest() == ids[role]["agent"]
        )
    trial = load_trial(candidate)
    timing = read(PREVIOUS / "edge-sensitivity.json")
    frames = set(map(int, timing["changed_replies"]))
    [road] = [
        k
        for k, v in read(PREVIOUS / "courses.json")["primary"].items()
        if v == timing["course"]
    ]
    races = [root / group / road / (road + "-trial") for group in ("reference", "live")]
    calls = [capture(agent, race, frames) for race in races]
    encodings = []
    for race in races:
        enc = set()
        for file in (race / "pictures").glob("*.jpg"):
            with Image.open(file) as pic:
                assert pic.format == "JPEG"
                enc.add(
                    (
                        pic.size,
                        JpegImagePlugin.get_sampling(pic),
                        tuple(
                            (k, tuple(v)) for k, v in sorted(pic.quantization.items())
                        ),
                    )
                )
        encodings.append(sorted(enc))
    rows = {}
    for frame in sorted(frames):
        pair = [call[frame] for call in calls]
        rows[str(frame)] = {
            "baseline": [v[2] for v in pair],
            "candidate": [
                list(trial.track_course(*args, **settings))
                for args, settings, _plan in pair
            ],
            "maps": {},
        }
        assert (
            rows[str(frame)]["baseline"]
            == timing["changed_replies"][str(frame)]["original"]
        )
        for kind, index in (("obstacles", 1), ("refills", 2)):
            original = [v[0][index] for v in pair]
            solid = [filtered(trial, mask) for mask in original]

            def different(maps):
                diff = ImageChops.difference(*maps)
                return diff.width * diff.height - diff.histogram()[0]

            rows[str(frame)]["maps"][kind] = {
                "original_different_pixels": different(original),
                "filtered_different_pixels": different(solid),
            }
    return {
        "road": timing["course"],
        "encodings_identical": encodings[0] == encodings[1],
        "encoding_profiles": [len(e) for e in encodings],
        "decisions": rows,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for k in ("root", "baseline", "candidate", "kit"):
        p.add_argument(k, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = audit(
        *(getattr(a, k).resolve() for k in ("root", "baseline", "candidate", "kit"))
    )
    # Round-trip tuples the same way as the retained comparison.
    result = json.loads(json.dumps(result))
    dest = HERE / "edge-probes.json"
    if a.check:
        assert read(dest) == result
    else:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    print({f: (r["baseline"], r["candidate"]) for f, r in result["decisions"].items()})
