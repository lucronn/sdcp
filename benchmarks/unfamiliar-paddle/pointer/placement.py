"""Read when the last requested paddle position became visible before the first return."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from boards import timeline
from check_external import contents
from referee import read, referee


def placement(archive):
    files = contents(archive)
    history = json.loads(files["pictures.json"])
    photo = lambda key: files["pictures/" + key + ".jpg"]
    (contact, *later) = referee(history, photo, "court_a")["returns"]
    impact_time = contact["time"]
    actions = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    moves = [(row["seconds"], row["params"]) for row in actions if row["tool"] == "move" and row["seconds"] < impact_time]
    final = moves[-1][1]
    first_request = moves[-1][0]
    for t, position in reversed(moves[:-1]):
        if position != final:
            break
        first_request = t
    frames = {t: (key, read(photo(key), "court_a")) for t, key in timeline(files) if first_request <= t <= impact_time}
    target_x = final["x"]
    def aligned(row):
        guard = row["guard"]
        return guard is not None and abs(sum(guard) / 2 - target_x) <= 1
    assert not aligned(frames[first_request][1]) and aligned(frames[impact_time][1])
    settled = impact_time
    for t, (_, row) in sorted(frames.items(), reverse=True):
        if not aligned(row):
            break
        settled = t
    assert list(sorted(frames)) == [i / 20 for i in range(round(first_request*20), round(impact_time*20)+1)]
    key, at_contact = frames[impact_time]
    assert at_contact["guard"][0] <= at_contact["ball"][0] <= at_contact["guard"][1]
    return dict(request_s=first_request, target_x=target_x, first_pictured_in_position_s=settled,
                contact_s=impact_time, in_position_before_contact_s=round(impact_time-settled, 2),
                paddle_bounds_at_contact=at_contact["guard"], ball_at_contact=at_contact["ball"],
                pictured_in_position_sha256=frames[settled][0], contact_sha256=key,
                requested_moves_in_episode=sum(row["tool"]=="move" for row in actions),
                distinct_positions_in_episode=len({(row["params"]["x"],row["params"]["y"])
                                                  for row in actions if row["tool"] == "move"}))


if __name__ == "__main__":
    print(json.dumps(placement(Path(sys.argv[1])), indent=2))
