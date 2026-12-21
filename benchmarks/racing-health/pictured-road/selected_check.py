"""Compare the installed notebook's anonymous repeat with its qualification race."""

import argparse
import json
import tarfile

from results import HERE, episode, read


def observations(folder):
    with tarfile.open(folder / "game.tar.gz") as bundle:
        packets = json.load(bundle.extractfile("pictures.json"))
        rows = [json.loads(line) for line in bundle.extractfile("turns.jsonl")]
    pictures = {round(t * 20): key for p in packets for t, key in p["recent"]}
    actions = {r["frame"]: (r["tool"], r["params"]) for r in rows}
    return pictures, actions


def compare(*, save_peak=False):
    trial = HERE / "B-trial"
    installed = HERE / "selected-check"
    result = episode(installed, read(HERE / "cases.json")["B"], read(HERE / "identity.json")["trial"],
                     save_peak=save_peak)
    before_frames, before_actions = observations(trial)
    repeat_frames, repeat_actions = observations(installed)
    return dict(peak=result["peak"], decisions=result["decisions"], frames=result["gateway_frames"],
                matching_frames=sum(before_frames[n] == key for n, key in repeat_frames.items()),
                matching_controls=sum(before_actions[n] == action for n, action in repeat_actions.items()),
                matching_peak=result["peak"] == read(HERE / "results.json")["B"]["trial"]["peak"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = compare(save_peak=not args.check)
    if args.check:
        assert result == read(HERE / "selected-check.json")
        assert result["matching_peak"]
    print(json.dumps(result, indent=2))
