"""Check each inferred restart against the independently pictured title and the live reply."""
import json
from pathlib import Path
from types import SimpleNamespace
import sys

from native import BENCH, CASES, HERE, load


def check(root, kit, source, result):
    if (source / "flap_flight.py").read_bytes() != (HERE / "flap_flight.py").read_bytes():
        raise ValueError("Expected the installed frozen flight policy")
    sys.path[:0] = [str(source), str(kit), str(BENCH / "unfamiliar-paddle")]
    from agent import component_boxes, game_thumbnail, round_binding, shared_game_label_reader
    from camera_replay import camera_turns
    from flap_flight import flap_key, FlapFlight
    from kaggle_evaluation.core.relay import Client
    serialize = Client("127.0.0.1").serialize_request
    out = {}
    for name, *_ in CASES:
        folder = root / (name + "-revised")
        audited = result[name]["revised"]
        windows = audited["titles"]
        entries = []
        player = None
        for turn, _, packet, _, _ in camera_turns(folder, audited["decisions"], serialize):
            obs = SimpleNamespace(**packet)
            if player is None:
                controls = obs.info["controls"].lower()
                key = flap_key(controls, obs.info["description"].lower())
                player = FlapFlight(key, controls, round_binding(controls))
            before = player.title
            action = player.decide(obs, game_thumbnail, component_boxes, shared_game_label_reader())
            if action != (turn["tool"], turn["params"]):
                raise ValueError(f"Installed controller differs from the live reply in {name} at {turn['frame']}")
            if player.title is before:
                continue
            frame = turn["frame"]
            window = next((w for w in windows if w["start"] <= frame <= w["end"]), None)
            if window is None or action != ("press_key", {"key":"Space"}):
                raise ValueError(f"Start outside the independently pictured title in {name} at {frame}")
            entries.append(dict(frame=frame, title_first=window["start"], title_last=window["end"],
                                jpeg=turn["image_sha256"], initial=before is None))
        out[name] = dict(matched_live_decisions=audited["decisions"], starts=entries,
                         photographed_titles_without_a_start=[w["start"] for w in windows
                             if not any(w["start"] <= e["frame"] <= w["end"] for e in entries)])
    return out


if __name__ == "__main__":
    root,kit,source,report = map(Path,sys.argv[1:])
    print(json.dumps(check(root,kit,source,load(report)),indent=2))
