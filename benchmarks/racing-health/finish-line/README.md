# How the racer uses its last second

The Off Line racer plans its next four steering frames by looking 26 frames ahead. That matters at a corner. With 1.2 seconds left on a 20 fps clock, the previous command already owns four frames. I changed the planner to consider just the 20 its next command could still affect. [Frozen change](planner.patch) · [Original test plan](registration.md)

On a Mac development road the previous car left the scoring stripe and the trial stayed on it. The final pictures show **107 and 110**. The automatic reader last confirmed **109** for the trial one decision earlier. The registered comparison counts 107 / 109. On Ubuntu the previous car recovered in time and both scored 110. [Watch the 14-second replay](https://lucronn.github.io/sdcp/#replay-53986ed390c0deb5) · [See both final HUDs](finish.jpg) · [Original image hashes and visual reading](mac-final-hud.json)

## First attempts

Both cars scored **3,530** on the ten-minute unmodified course and tied on all four fresh roads. I kept the Fifteen notebook selected for contest practice. Each pair below gives previous / clock-aware. The primary measure is the highest corroborated score in one life. A green frame is one pictured frame with the car on the scoring stripe.

| Host and road | Game seconds | Best points | Green frames | Crashes | Last confirmed points |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac · Development · 523103 | 20.6 | 107 / 109 | 359 / 368 | 0 / 0 | 107 / 109 |
| Ubuntu · Development · 523103 | 20.6 | 110 / 110 | 367 / 368 | 0 / 0 | 110 / 110 |
| Ubuntu · Unmodified official course | 600 | 3530 / 3530 | 11745 / 11745 | 0 / 0 | 3530 / 3530 |
| Ubuntu · 606156 | 120 | 665 / 665 | 2217 / 2217 | 0 / 0 | 665 / 665 |
| Ubuntu · 184731 | 120 | 692 / 692 | 2308 / 2308 | 0 / 0 | 692 / 692 |
| Ubuntu · 781664 | 120 | 649 / 649 | 2155 / 2155 | 0 / 0 | 649 / 649 |
| Ubuntu · 369024 | 120 | 676 / 676 | 2253 / 2253 | 0 / 0 | 676 / 676 |

The short development finish came from a previously recorded road. The official course kept its original layout and ten-minute clock. I registered the four new seeds and their two-minute clocks before playing them. The two notebooks ran in separate organizer processes. The previous and trial notebooks each received 2,999 requests. Each received 11,996 native pictures through 599.8 seconds. The organizer drew 12,000 frames per entrant. The last four drawn frames came after the final camera packet. On this course both the pictures and the requested moves matched all the way to the finish. [Ubuntu scorecards](ubuntu.json) · [Mac scorecard](mac.json) · [First native runs](https://github.com/lucronn/sdcp/actions/runs/51970091344)

On the four fresh roads, **595 of 600** visible off-stripe frames came before the final 1.5 seconds in the previous car. The off-stripe time came in 135 separate intervals. The longest lasted 0.95 seconds, and 415 of the 600 frames came in intervals shorter than two decisions. [Interval counts](departures.json) · [Recount the intervals](departures.py)

The registered promotion rule required a win on the full course or on two fresh roads, along with matching early behavior and no loss of points or added crashes. [Qualification](qualification.json)

## The steering change

At 19.40 seconds both development drivers saw the same camera on each host. The previous car asked to move up for three frames. The trial coasted. The applied keys first differed at frame 393 and the first different image arrived at frame 394. Restoring the longer horizon on that exact trial state restored the previous reply on both hosts. [Decision replays](decisions.json) · [Causal check](decision.py)

In an additional Mac timing check, the same seven late cameras took **5.25 ms** of CPU time with the old horizon and **4.86 ms** with the bounded horizon, summed across requests. I alternated the order over 20 repetitions per camera and took the median at each request. Full camera-to-reply latency includes other work. The score rule above was fixed before this timing check. [Timing samples](timing.json) · [Timing code](timing.py)

## Recheck the originals

The Mac starter circuit matched the previous notebook on all 149 pictures and controls in each of the other three games. The 30-second starter race scored 168 / 168, with 146 of 149 pictures and controls matching. This was a separate compatibility check. [Starter scorecards](mac-starters.json) · [Starter verifier](starters.py)

The trial installed six compiled helpers and passed 939 tests. The verifier compares the original pictures, stripe readings, controls, game clock, saved output and both notebook identities. All **11,198** recorded decisions across the seven pairs reproduced. Every paired course produced identical controls and images before the planning horizon shortened. The organizer returned no raw score for these offline races and saved 0.0 to its output. The points above come from the game's HUD. [Installed test output](installed-tests.txt) · [Artifact digests](archives.json) · [Experiment downloads](https://github.com/lucronn/sdcp/releases/tag/racing-finish-line)

Use Python 3.12, the [practice requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg and zstd. From this directory, give each replay a new work directory. The cache can be shared.

    python reproduce.py mac development /tmp/race-cache /tmp/race-mac
    python reproduce.py ubuntu stock /tmp/race-cache /tmp/race-stock
    python reproduce.py ubuntu fresh-b /tmp/race-cache /tmp/race-fresh-b
    python starters.py mac /tmp/race-cache

The other Ubuntu cases are development, fresh-a, fresh-c and fresh-d. The official course uses both stock downloads. [Replay program](reproduce.py) · [Selection issue](https://github.com/lucronn/sdcp/issues/273)
