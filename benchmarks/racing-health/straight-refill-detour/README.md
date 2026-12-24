# Can the extra tick reach a refill?

On the original road, the previous driver turned right where the selected car turned left. The game picture showed a refill eight sideways steps from the car. On two other roads the extra time changed the driver's move, but a straight drive reached an empty patch. [Earlier races](../one-extra-detour-tick/) · [Candidate patch](planner.patch)

The candidate gives an extra 50 ms only to a column where a straight sideways drive at the car’s current height reaches a pictured refill without touching a pictured obstacle. The ordinary budget and pickup value still apply everywhere else. [Frozen notebooks](builds.json)

The packaged player reproduced all 599 decisions in each of the three named camera histories. The full historical replays used the candidate’s own planner on the original frames. [Three recorded prefixes](prefixes.json) · [Reproduce them](prefixes.py)

## Registered comparison

First compare the packaged entrant against all 599 replies in each of three original recordings. It must follow the crash-free 670-point Ubuntu trial and the selected 680- and 612-point drivers for their complete routes. If a history diverges, run fresh native diagnostics on the original target and each failed course and report the actual outcome. If all three match, test the target on Mac in reversed entrant order and use Ubuntu to race the four registered references and eight previously unseen seeds. Each pair must preserve all 599 replies and 2,396 original pictures. Retain the first attempt and allow one paired repeat for an incomplete clock. [Roads and entrant order](courses.json)

Protect the clean 680-point reference, total points, best life and crash count on the other courses. On the original target require the autonomous right turn at 19.8 seconds and at least 665 points without crashing. A fresh road must improve on actual changed steering before the four standard games and notebook save checks can qualify this candidate for selection.
