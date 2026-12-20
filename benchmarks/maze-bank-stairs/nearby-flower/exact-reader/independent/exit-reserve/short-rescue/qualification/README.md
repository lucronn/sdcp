# Two ten-minute maze comparisons

| Practice board | Installed | Candidate | Difference |
| --- | ---: | ---: | ---: |
| [April 24](april-regression.json) | 10,030 | **10,320** | +290 |
| [September 16](september-regression.json) | 1,504 | **1,632** | +128 |

Each notebook played once per board. All **11,996 scheduled turns** arrived with a clean response. Scores come from the game’s on-screen counters. The public practice organizer reported an unavailable official score and wrote zero to its score file.

**April 24.** Both players made the same first 2,385 moves. On floor 71 the installed player went up for food. The candidate went down the stairs and entered the next room 3.2 seconds sooner. It reached floor 86 with 120 food and matched the earlier 10,320-point player on all 2,999 pictures and moves. [Installed game](april-regression-parent.tar.xz) · [Candidate game](april-regression-candidate.tar.xz) · [Earlier high](../../../../mac/april.tar.xz)

**September 16.** After 450 identical turns, the candidate took the stairs on floor 10. That cost it on the first life, **216 to 264**. Later both reached floor 32, where the candidate had four more food. The earlier successful food pickup on floor 10 was preserved by both players. [Installed game](september-regression-parent.tar.xz) · [Candidate game](september-regression-candidate.tar.xz) · [Decision replay](september-decision.json)

![The original September junction with each player's arrow, alongside the ten-minute score curves](september.png)

On April’s 1,924 matching changed pictures before the routes split, median time for the organizer to receive a reply fell from **8.69 to 6.71 ms**. September’s 352 matching changed pictures measured **8.86 to 7.28 ms**. Each pair used the same Mac. The measurement includes the notebook and local relay. [April timings](april-regression.json) · [September timings](september-regression.json)

The older 352-point reference was played on **April 17**, the date on its opening picture. A separate pair checks the candidate on that board before either fresh board opens. [Original pictures and decisions](references.json) · [Registered sequence](../remaining-qualification.md)

The recorder also reproduced the entire April 24 game offline. One partial board cost 685 bytes and extended the replay from 679 to all 2,999 actions. [How to reproduce all 2,999 decisions](partial-readings/)

Recheck the original pictures, identities, scores and controls with `python check.py april-regression` and `python check.py september-regression` using Pillow and Polars. [Verifier](check.py) · [Figure source](figure.py)
