"""Account for game time lost before and after the last reachable decision."""
from argparse import ArgumentParser
import json
from pathlib import Path


def analyze(details):
    rows = {}
    for game in details["per_game_results"]:
        if game["render_stats"]["wall_s"] != 840:
            raise ValueError("This accounting expects the stock ten-minute schedule")
        cadence = game["cadence_stats"]
        waits = {int(points): n for points, n in cadence["lag"].items()}
        assert all(distance >= 1 and count >= 0 for distance, count in waits.items())
        # The stock organizer draws at 20 Hz and hands out decisions every four
        # frames. A final point cannot supply an effect after the episode stops.
        final_frame = round(game["elapsed_s"] * 20)
        scheduled = 600 * 20 // 4 - 1
        reachable = min(scheduled, max(0, final_frame // 4 - 1))
        applied = cadence["replies"] - cadence["refused"]
        extra_points = sum((distance-1)*n for distance, n in waits.items())
        assert 0 <= applied <= reachable <= scheduled
        rows[game["game_id"]] = dict(
            reached_slots=reachable, applied=applied, unfilled_at_end=reachable-applied,
            scheduled_after_end=scheduled-reachable, queued_replies=sum(waits.values()),
            replies_waiting_extra_points=sum(n for point,n in waits.items() if point>1),
            extra_points_in_histogram=extra_points, lag_in_points=cadence["lag"],
            delayed_wall_clock_counter=cadence["behind"],
        )
    return rows


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("organizer_details", type=Path)
    opts = cli.parse_args()
    print(json.dumps(analyze(json.loads(opts.organizer_details.read_bytes())), indent=2))
