My previous practice player could remove a connected group. Give it two neighboring tiles to exchange and it waited through both 30-second games. I added a reader for rectangular grids and a planner that scores every neighboring swap in the picture. I want to know if it can make a row or column of three on boards it has never seen.

I froze these inputs before drawing the independent test seed or running the trial player in either game.

- Parent #378 `9f93057de147c0662785ce2eb38093027513bd3a48feb458f14638a11c4604ff`
- Trial `d9a1ba85f19499150a1523cfe05c57cbad0404776547bbae0c46b8d26fa991d8`
- Board generator and referee trials.py `64636599b72f1f2a12636bfd0d09e27335900031679d58bd154bc96b4e74b395`
- Browser pair schedule, referee, original game, reader and kit hashes in freeze.json `212bdf8a69752a209a008442c6a5be5db5c740185522fde453fd22f96c499d7d`

I’ll keep all 120 new boards. Half use two clicks and half use one drag. I’m looking for at least 114 legal exchanges, every completed move clearing the maximum possible number of tiles immediately, no illegal moves, zero activity on 120 negative cases and a 95th percentile under 100 ms. I used seed 395 for development, including a simulated acknowledgment that initially arrived a frame too early. I corrected its timing against the practice organizer before freezing.

I also made two 30-second browser courses. One has an 8×8 grid and requires two clicks. The second has seven columns, six rows and requires a drag. I’ll run parent then trial for clicks, trial then parent for drags. The two builds must see the same opening pictures in each pair. I require a gain and at least 12 confirmed swaps per course, no invalid swaps and no input timeouts. The referee checks the recorded input, selected cells, actual lines, flash, refill and visible counters. I used both titles for development, including a separate short practice probe that deliberately tried an illegal move in each one. The initial blank screen during setup is retained locally.

I’ll check 1,112 installed tests, both previous wording sets, all 168 shots and 336 controls from #378, the 596 public starter decisions and pictures and the 1 MiB upload limit. I’ll verify the private CPU save and replay the returned code before selecting it for practice. A leaderboard attempt is separate.
