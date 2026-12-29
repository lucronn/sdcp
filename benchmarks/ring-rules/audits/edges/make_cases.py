from pathlib import Path
import json
from itertools import permutations

original = "Move all the rings to the rightmost peg, one top ring at a time. A larger ring cannot rest on a smaller ring."
def cases():
    negatives = []
    for origin, target in permutations(("left", "middle", "right"), 2):
        route = f"from the {origin} peg to the {target} peg"
        for rule in ("You can't move a ring straight {}.", "Never transfer a disk {}.",
                     "It is forbidden to go {}.", "Moving {} is not allowed."):
            negatives.append(original + " " + rule.format(route))

    positives = []
    for action in ("carrying", "moving", "placing", "holding"):
        for comparison in ("smaller", "narrower"):
            positives.append("Move the tower of rings from the left peg to the right peg, "
                             "taking only one top ring per move. You can stack one ring on another "
                             f"only if the ring you are {action} is {comparison}.")
    return dict(equivalent=positives, incompatible=negatives)


if __name__ == "__main__":
    print(json.dumps(cases(), indent=2))
