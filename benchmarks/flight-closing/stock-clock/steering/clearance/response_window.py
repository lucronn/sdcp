"""Read the four game pictures per callback around the two first steering changes."""

from argparse import ArgumentParser, Namespace
from hashlib import sha256
import json
from math import dist
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyze import photo, read, turns
from ship_returns import acknowledged

PIVOTS = {"c": 484, "d": 540}


def capture(root, course, arm):
    stage = root / arm
    kit, source = stage / "kit", stage / "source"
    sys.path[:0] = [str(source), str(kit)]
    import practice_notebook as runner

    output = root / "short" / f"fresh-{course}-{arm}"
    window = {}
    pivot = PIVOTS[course]
    ordinary_run = runner.run_games

    def with_camera(*args, **kwargs):
        from kaggle_evaluation import gga_gateway

        request = gga_gateway.GGAGateway._observation_request

        def observe(gateway, obs, tools):
            frame = obs["frame"]
            if pivot <= frame <= pivot + 16:
                folder = output / "window"
                folder.mkdir(exist_ok=True)
                assert frame not in window
                series = []
                for seconds, jpeg in obs["frames"]:
                    image = sha256(jpeg).hexdigest()
                    path = folder / (image + ".jpg")
                    if not path.exists():
                        path.write_bytes(jpeg)
                    series.append([seconds, image])
                window[frame] = series
            return request(gateway, obs, tools)

        with patch.object(gga_gateway.GGAGateway, "_observation_request", observe):
            return ordinary_run(*args, **kwargs)

    args = Namespace(
        notebook=stage / "sdcp-contest.ipynb",
        output=output,
        games="asteroid_capitalist",
        minutes=0.5,
        hash_frames=True,
        headed=False,
        practice_seed_salt="closing-clearance-" + course,
    )
    with patch.object(runner, "run_games", with_camera):
        runner.practice(args, kit)
    assert sorted(window) == list(range(pivot, pivot + 17, 4))
    (output / "window.json").write_text(json.dumps(window, indent=2) + "\n")


def verify(root, score):
    from agent import game_frame, player_ship, white_pixels

    result = {}
    for course, pivot in PIVOTS.items():
        assert score["courses"][course]["first_control"]["turn"]["frame"] == pivot
        series = {}
        arms = {}
        for arm in ("released", "clearance"):
            name = f"fresh-{course}-{arm}"
            path = root / "short" / name
            short, long = turns(path), turns(root / name)
            assert len(short) == 149
            full = read(root / name / "practice.json")
            report = read(path / "practice.json")
            assert (
                report["game_s"] == 30
                and report["wall_capped_s"] is None
                and not any(report[k] for k in ("agent_errors", "refused", "dropped"))
            )
            assert all(
                report[k] == full[k]
                for k in ("seed", "notebook_sha256", "source_sha256", "practice_seed_salt")
            )
            assert all(
                all(x[k] == y[k] for k in ("frame", "tool", "params", "image_sha256"))
                for x, y in zip(short, long)
            )
            rows = {r["frame"]: r for r in short}
            assert acknowledged(rows[pivot], rows[pivot + 4])
            images = {}
            window = read(path / "window.json")
            assert sorted(map(int, window)) == list(range(pivot, pivot + 17, 4))
            for key, parts in window.items():
                frame = int(key)
                assert [round(t * 20) for t, _ in parts] == list(range(frame - 3, frame + 1))
                assert parts[-1][1] == rows[frame]["image_sha256"]
                for seconds, image in parts:
                    im, _ = game_frame(photo(path / "window", image))
                    bands = im.split()
                    center = player_ship(*bands, white_pixels(*bands))
                    images[round(seconds * 20)] = {
                        "jpeg": image,
                        "hull": list(center) if center is not None else None,
                        "delivery_frame": frame,
                    }
            series[arm] = images
            arms[arm] = {
                "receipt_frame": rows[pivot + 4]["previous"]["run_frame"],
                "matching_decisions": len(short),
            }
        a, b = series["released"], series["clearance"]
        assert a.keys() == b.keys()
        assert all(a[f]["jpeg"] == b[f]["jpeg"] for f in a if f <= pivot)
        first = next((f for f in sorted(a) if a[f]["jpeg"] != b[f]["jpeg"]), None)

        def separated(f):
            return (
                f in a
                and a[f]["hull"] is not None
                and b[f]["hull"] is not None
                and dist(a[f]["hull"], b[f]["hull"]) >= 2
            )

        located = next((f for f in sorted(a) if f > pivot and separated(f) and separated(f + 1)), None)

        def timing(frame):
            if frame is None:
                return None
            return {
                "frame": frame,
                "picture_delay_ms": 50 * (frame - pivot),
                "delivery_delay_ms": 50 * (a[frame]["delivery_frame"] - pivot),
                "released": a[frame],
                "clearance": b[frame],
            }

        result[course] = {
            "control_frame": pivot,
            "original_frames_per_arm": len(a),
            "arms": arms,
            "first_different_jpeg": timing(first),
            "first_of_two_separated_positions": timing(located),
            "confirmation": timing(located + 1) if located is not None else None,
        }
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--capture", nargs=2, metavar=("COURSE", "ARM"))
    args = cli.parse_args()
    root = args.root.resolve()
    if args.capture:
        capture(root, *args.capture)
    else:
        sys.path.insert(0, str(root / "released/source"))
        print(json.dumps(verify(root, read(root / "results.json")), indent=2))
