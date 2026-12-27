# Can I find a shorter finish before the first planned move?

The [previous keyboard trial](../confirmed-route/README.md) took 68, 77 and 55 slides. On the middle board it kept its initial 80-slide plan until its first native improvement 13.4 seconds into the game. Those three recordings and 64 locally shuffled arrangements informed the search. I chose the weight on the number of arrangements improved in the shuffle test. The two new games are the independent test.

Use [cleared-entry](release.json) and the [frozen candidate](package.json). Both players receive the same pictures at the opening and the same instruction to use the arrows. The original solver checks up to 250,000 positions for an exact finish. On exhaustion the trial can expand another 20,000 positions, ordered by five times the slides used plus nine times the walking distance left. Accept a shorter plan only after checking every adjacent swap through the goal. A confirmed slide can still trigger another exact search.

| Name | Shuffle | Arrow moves | Hosts |
| --- | ---: | --- | --- |
| prior-tile | 596243 | tile | Ubuntu |
| prior-gap | 713986 | gap | Ubuntu, Mac |
| prior-last | 462817 | tile | Ubuntu |
| new-gap | 592147 | gap | Ubuntu, Mac |
| new-tile | 809361 | tile | Ubuntu, Mac |

Run the first pair on each registered board and host using the pinned 4×4 Fifteen practice game at 840 × 700. Play the candidate first on gap boards and the selected player first on tile boards. Retain failures. Each player gets 90 game seconds. Score with an independent solved picture and match every legal swap to its input. Require 449 replies, 1,796 supplied frames, 448 clean following receipts, zero timeouts, every reply within 200 ms and a photographed solve that lasts to the end. Replay the trial against all 449 original requests.

For integration require fewer than 200 slides on the three earlier Ubuntu boards combined and a shorter plan at the first calibrated decision on at least one of them. Both new games must stay solved on each host. Require fewer slides in total across the two new games on each host and no extra slides or later finish on any compared board. This test qualifies development changes. Contest selection has a separate check.
