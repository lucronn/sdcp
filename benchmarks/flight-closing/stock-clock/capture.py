"""Play the published notebook and preserve each delivered decision picture."""
from argparse import ArgumentParser, Namespace
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch


def save_picture(folder, jpeg, reference=None):
    """Retain the delivered bytes, sharing an immutable reference picture when possible."""
    key = sha256(jpeg).hexdigest()
    target = folder / (key + ".jpg")
    if target.is_file():
        return key
    folder.mkdir(exist_ok=True)
    if reference is not None:
        previous = reference / target.name
        try:
            if not previous.is_symlink() and previous.is_file() and previous.read_bytes() == jpeg:
                target.hardlink_to(previous)
                return key
        except OSError:
            # An unavailable reference or a cross-volume link still allows an independent recording.
            pass
    try:
        target.write_bytes(jpeg)
    except OSError:
        target.unlink(missing_ok=True)
        raise
    return key


def capture(stage, output, minutes=10, *, seed_salt=None, game="asteroid_capitalist", score_strips_only=False,
            practice_date=None, reference_pictures=None, profile_decisions=False):
    stage, output = stage.resolve(), output.resolve()
    if output.exists():
        raise FileExistsError(output)
    if score_strips_only and game != "blarglike":
        raise ValueError("The score-strip region is defined only for Blarglike")
    if reference_pictures is not None:
        if score_strips_only:
            raise ValueError("A picture reference applies only to complete picture captures")
        if not reference_pictures.is_dir():
            raise NotADirectoryError(reference_pictures)
    kit, source = stage/"kit", stage/"source"
    sys.path[:0] = [str(source), str(kit)]
    from practice_notebook import Observations, practice

    original = Observations.record
    args = Namespace(notebook=stage/"sdcp-contest.ipynb", output=output, games=game,
                     minutes=minutes, hash_frames=True, headed=False, practice_seed_salt=seed_salt,
                     practice_date=practice_date, profile_decisions=profile_decisions)

    def run():
        practice(args, kit)
        if profile_decisions:
            ready = (output / "notebook/listening.json").read_bytes()
            metadata = json.loads(ready)
            receipt = json.loads((output / "practice.json").read_bytes())
            if (metadata["notebook_sha256"] != receipt["notebook_sha256"]
                    or metadata["profile_clock"]["session"] != receipt["decision_timing"]["clock_session"]):
                raise ValueError("The camera and participant clocks belong to different runs")
            (output / "camera-clock.json").write_bytes(ready)
    if score_strips_only:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "maze-control-clock/headless-mesa"))
        from strips import write_strips

        output.parent.mkdir(parents=True, exist_ok=True)
        with write_strips(output, output/"score-strips.zip", output.parent) as writer:
            def record_score(observer, log, packet, reply, elapsed_ms):
                writer.jpeg(packet["image"])
                return original(observer, log, packet, reply, elapsed_ms)

            with patch.object(Observations, "record", record_score):
                run()
        return

    final_pair = []
    def record(observer, log, packet, reply, elapsed_ms):
        save_picture(observer.folder / "decision-pictures", packet["image"], reference_pictures)
        final_pair[:] = packet.get("frames", ())[-2:]
        return original(observer, log, packet, reply, elapsed_ms)

    try:
        with patch.object(Observations, "record", record):
            run()
    finally:
        if final_pair:
            photos = []
            for seconds, jpeg in final_pair:
                key = save_picture(output / "decision-pictures", jpeg, reference_pictures)
                photos.append([seconds,key])
            (output/"last-pair.json").write_text(json.dumps(photos)+"\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--minutes", type=float, default=10)
    cli.add_argument("--seed-salt")
    cli.add_argument("--practice-date", type=date.fromisoformat, metavar="YYYY-MM-DD",
                     help="Use the practice organizer's dated board")
    cli.add_argument("--game", choices=("asteroid_capitalist", "blarglike"), default="asteroid_capitalist")
    cli.add_argument("--score-strips-only", action="store_true",
                     help="Archive the exact Blarglike scoreboard at each decision")
    cli.add_argument("--profile-decisions", action="store_true",
                     help="Retain the gateway and participant clocks with the decision pictures")
    cli.add_argument("--reference-pictures", type=Path, metavar="DIRECTORY",
                     help="Share identical original JPEGs with a completed recording on the same filesystem")
    args = cli.parse_args()
    capture(args.stage.resolve(), args.output.resolve(), args.minutes, seed_salt=args.seed_salt,
            game=args.game, score_strips_only=args.score_strips_only, practice_date=args.practice_date,
            reference_pictures=args.reference_pictures, profile_decisions=args.profile_decisions)
