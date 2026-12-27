"""Check the first changed decision using the previous seven trial recordings."""
import json

from build_player import HERE, BASE, digest, read
from measure_bar import recording, witness


def history():
    old, trial = (read(HERE / "controls" / f"old-{role}.json")["games"] for role in ("selected", "trial"))
    control = read(BASE / "controls/live-trial.json")["games"]
    assert old.keys() == trial.keys() == control.keys()
    events = {}
    for case, original in old.items():
        candidate = trial[case]
        path = BASE / f"{case}-trial.tar.xz"
        assert digest(path) == original["archive"] == candidate["archive"] == control[case]["archive"]
        assert not original["changes"] and not original["restores"]
        assert original["replies"] == candidate["replies"] == 899
        assert original["reply_sha256"] == control[case]["reply_sha256"]
        changed = candidate["changes"]
        if not candidate["restores"]:
            assert not changed and candidate["reply_sha256"] == original["reply_sha256"]
            continue
        camera = recording(path)
        for frame in candidate["restores"]:
            evidence = witness(camera, frame)
            events[f"{case}-{frame}"] = dict(first_difference=changed[0] if changed else None,
                                            previous=evidence)
    return dict(games=len(old), replies=sum(g["replies"] for g in old.values()), events=events)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use assertions for replay verification")
    print(json.dumps(history(), indent=2))
