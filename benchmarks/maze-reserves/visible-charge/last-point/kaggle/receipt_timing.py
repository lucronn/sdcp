"""Compare when the organizer received and ran each action, in game frames."""

from collections import Counter
from itertools import pairwise

from verify import clean_receipt, ledger


def pairs(folder):
    rows = ledger(folder)
    for previous, observation in pairwise(rows):
        if not clean_receipt(observation, previous):
            raise ValueError(f"Missing organizer confirmation at {observation['frame']}")
        yield previous, observation["previous"]


def compare_timing(control, saved):
    histogram = Counter()
    first_difference = None
    for (left, before), (right, after) in zip(pairs(control), pairs(saved), strict=True):
        if (left["frame"], left["tool"], left["params"]) != (right["frame"], right["tool"], right["params"]):
            raise ValueError("A timing comparison requires the same move for the same observation")
        received = after["received_frame"] - before["received_frame"]
        executed = after["run_frame"] - before["run_frame"]
        histogram[received, executed] += 1
        if first_difference is None and (received or executed):
            first_difference = dict(decision_frame=left["frame"], tool=left["tool"],
                                    original_received=before["received_frame"], saved_received=after["received_frame"],
                                    original_executed=before["run_frame"], saved_executed=after["run_frame"])
    return dict(acknowledged=sum(histogram.values()),
                deltas=[dict(received=key[0], executed=key[1], count=n) for key, n in sorted(histogram.items())],
                first_difference=first_difference)


def host_timings(stock_control, stock_saved, maze_control, maze_saved, roster):
    return dict(stock={game: compare_timing(stock_control / game, stock_saved / game) for game in roster},
                maze=compare_timing(maze_control, maze_saved))
