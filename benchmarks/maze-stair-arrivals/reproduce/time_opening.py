"""Time a 30-second March game through the normal gateway on either notebook."""

import argparse
from datetime import date
from hashlib import sha256
from pathlib import Path
import sys


def play(project, official, notebook, output, probes, game="blarglike", picture=None):
    sys.path.insert(0, str(probes))
    import join_trace
    import trace_race

    if picture is not None:
        sys.path[:0] = [str(project), str(official)]
        import practice_notebook

        original = practice_notebook.Observations.record

        def record(self, log, packet, reply, elapsed):
            original(self, log, packet, reply, elapsed)
            if packet["frame"] == picture:
                raw = packet["image"]
                (output / (sha256(raw).hexdigest() + ".jpg")).write_bytes(raw)

        practice_notebook.Observations.record = record

    trace_race.main(
        project,
        official,
        notebook,
        output,
        game=game,
        practice_date=date(2026, 3, 11),
    )
    join_trace.main(output, output.parent / (output.name + ".json.gz"), game=game)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "notebook", "output", "probes"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    parser.add_argument("--game", default="blarglike")
    parser.add_argument("--picture", type=int)
    play(**vars(parser.parse_args()))
