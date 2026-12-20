# Two maze wins and a failed April 17 comparison

| Practice board | Installed | Candidate | Difference |
| --- | ---: | ---: | ---: |
| [April 24](april-regression.json) | 10,030 | **10,320** | +290 |
| [September 16](september-regression.json) | 1,504 | **1,632** | +128 |
| [April 17](april-17.json) | **352** | 300 | −52 |

Each notebook played once per board. All **17,994 scheduled turns** arrived with a clean response. Scores come from the game’s on-screen counters. The public practice organizer reported an unavailable official score and wrote zero to its score file.

**April 24.** Both players made the same first 2,385 moves. On floor 71 the installed player went up for food. The candidate went down the stairs and entered the next room 3.2 seconds sooner. It reached floor 86 with 120 food and matched the earlier 10,320-point player on all 2,999 pictures and moves. [Installed game](april-regression-parent.tar.xz) · [Candidate game](april-regression-candidate.tar.xz) · [Earlier high](../../../../mac/april.tar.xz)

**September 16.** After 450 identical turns, the candidate took the stairs on floor 10. That cost it on the first life, **216 to 264**. Later both reached floor 32, where the candidate had four more food. The earlier successful food pickup on floor 10 was preserved by both players. [Installed game](september-regression-parent.tar.xz) · [Candidate game](september-regression-candidate.tar.xz) · [Decision replay](september-decision.json)

![The original September junction with each player's arrow, alongside the ten-minute score curves](september.png)

On April’s 1,924 matching changed pictures before the routes split, median time for the organizer to receive a reply fell from **8.69 to 6.71 ms**. September’s 352 matching changed pictures measured **8.86 to 7.28 ms**. The April 24 and September 16 pairs ran alongside each other on one Mac, with the installed notebook first on each board. The measurement includes the notebook and local relay. [April timings](april-regression.json) · [September timings](september-regression.json)

**April 17.** The installed player reproduced all 2,999 turns of the older 352-point game. Both notebooks took the original productive flower on floor 12 and gained food. Later on that floor the installed player went right, picked up another food and reached floor 13 in 2.4 seconds. The candidate went up the stairs in 0.4 seconds. Its best life reached floor 15 with 20 food. The installed version reached floor 16 with 22. The candidate missed the registered 352 threshold, so the installed notebook remains selected and the two fresh boards and December holdout remain unopened. [Installed game](april-17-parent.tar.xz) · [Candidate game](april-17-candidate.tar.xz) · [Three real stair choices](junctions.json)

For an offline test I bypassed just the candidate’s adjacent-stair override. It then reproduced **all 2,999 recorded controls of the installed 352-point game**. The normal candidate first differed at turn 467. Against its own 300-point game those outcomes reversed. This tests controls on the two recorded routes. [Four replay results](stair-ablation.json) · [Reproduce the comparison](stair_ablation.py)

[Original pictures and decisions](references.json) · [Registered sequence](../remaining-qualification.md)

A separately frozen player turned right at that same April 17 junction and finished at 352. All 2,999 pictures and moves matched the installed version. [See the detour and each life's score](../three-move-detour/)

The recorder also reproduced the entire April 24 game offline. One partial board cost 685 bytes and extended the replay from 679 to all 2,999 actions. [How to reproduce all 2,999 decisions](partial-readings/)

Recheck the original pictures, identities, scores and controls with `python check.py april-regression` and `python check.py september-regression`. Use `python check.py april-17` for the third board using Pillow and Polars. [Verifier](check.py) · [Figure source](figure.py)
