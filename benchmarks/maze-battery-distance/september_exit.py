"""Match the September floor-17 decision by its actual picture after an earlier delivery gap."""

from hashlib import sha256
import json

from course import HERE, DATES, action, check_photo, crossing, read_game, read_picture
from routes import accepted


def check():
    ids = json.loads((HERE / "identity.json").read_bytes())
    trial = HERE / "september"
    pictures = trial / "pictures"
    old_folder = HERE.parent / "maze-next-floor/september-control-repeat"
    control, earlier = read_game(old_folder, DATES["september"], ids["selected"], ids["selected_agent"])
    tested, later = read_game(trial, DATES["september"], ids["candidate"], ids["candidate_agent"])
    assert control["seed"] == tested["seed"] and control["opening"] == tested["opening"]
    left = {row["frame"]: row for row in earlier}
    right = {row["frame"]: row for row in later}
    [offer] = json.loads((trial / "batteries.json").read_bytes())
    new = offer["frame"]
    source = right[new]
    baseline = json.loads((HERE / "september-selected-replay.json").read_bytes())
    candidate = json.loads((HERE / "september-candidate-replay.json").read_bytes())
    assert baseline["notebook"] == ids["selected"] and baseline["first_difference"] == new
    assert candidate["notebook"] == ids["candidate"] and candidate["matched"] == len(later)
    assert source["params"] == offer["issued"] == {"key": offer["proposed"]}
    assert baseline["recorded"] == [source["tool"], source["params"]]
    [old] = [row["frame"] for row in earlier if row["image_sha256"] == source["image_sha256"]
             and [row["tool"], row["params"]] == baseline["replayed"]]
    assert left[old]["maze_tiles"] == source["maze_tiles"] and left[old]["hud"] == source["hud"]
    check_photo(source, pictures)
    earlier_path, later_path = crossing(left, old), crossing(right, new)
    assert earlier_path and later_path and later_path["arrows"] == ["ArrowLeft"]
    a, b = earlier_path["arrival"]["frame"], later_path["arrival"]["frame"]
    assert left[a]["hud"]["floor"] == right[b]["hud"]["floor"] == 18
    assert left[a]["hud"]["nutrients"] == right[b]["hud"]["nutrients"] == 26
    check_photo(right[b], pictures)
    observed = []
    for offset in range(0, 100, 4):
        x, y = left[a+offset], right[b+offset]
        assert action(x) == action(y)
        if offset:
            assert accepted(x, left[a+offset-4]) and accepted(y, right[b+offset-4])
        observed.append(dict(selected_frame=a+offset, trial_frame=b+offset,
                             selected_charge=x["hud"]["battery"], trial_charge=y["hud"]["battery"],
                             action=action(y)))
        if x["image_sha256"] == y["image_sha256"]:
            break
    else:
        raise AssertionError("The two crossings never showed an identical picture")
    shared = y["image_sha256"]
    photo = pictures / (shared + ".jpg")
    assert sha256(photo.read_bytes()).hexdigest() == shared
    assert read_picture(photo)[1] == x["hud"] == y["hud"]
    first_old, first_new = a+offset, b+offset
    identical = 0
    while first_old+4*identical in left and first_new+4*identical in right:
        x, y = left[first_old+4*identical], right[first_new+4*identical]
        if x["image_sha256"] != y["image_sha256"] or action(x) != action(y):
            break
        if identical and not (accepted(x,left[x["frame"]-4]) and accepted(y,right[y["frame"]-4])):
            break
        identical += 1
    peak_before = max(control["attempts"], key=lambda r:r["peak"])
    peak_after = max(tested["attempts"], key=lambda r:r["peak"])
    assert peak_before["peak_picture"] == peak_after["peak_picture"]
    step = peak_after["peak_frame"]-first_new
    assert 0 <= step < 4*identical and peak_before["peak_frame"] == first_old+step
    peak_file = pictures / (peak_after["peak_picture"]+".jpg")
    assert sha256(peak_file.read_bytes()).hexdigest() == peak_after["peak_picture"]
    assert read_picture(peak_file)[1]["score"] == control["peak"] == tested["peak"]
    return dict(date=DATES["september"], selected=earlier_path, trial=later_path,
                prior_matching_on_trial_inputs=baseline["earlier_matching"],
                charge_after_stairs=observed, first_identical_jpeg=shared,
                identical_pictures_and_controls=identical,
                next_selected_frame=first_old+4*identical, next_trial_frame=first_new+4*identical,
                selected_peak_frame=peak_before["peak_frame"], trial_peak_frame=peak_after["peak_frame"],
                pictured_peak=control["peak"], decision_gaps=[control["missing"],tested["missing"]])


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
