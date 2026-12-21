# A warehouse that counts its goals

In the [first crate test](../), the player parked all four crates on an unfamiliar Boxoban board. The game still expected six rows with parked crates before printing “A Winner is You!” I kept that run and its failed win check. For this study I changed how the practice game recognizes a win.

| One minute per player | Installed player | Frozen crate planner |
| --- | --- | --- |
| Previously tested warehouse | 1 of 4 goals | Won in 7.20 s, 13 pushes |
| Fresh warehouse | 1 of 4 goals | Won in 11.20 s, 18 pushes |

The fresh board took 36 walking moves and 18 pushes. The last Left arrow moved the fourth crate onto its goal. Both notebooks replayed all 299 decisions from each of their games, **1,196 decisions** in total. [Watch the comparison](two-warehouses.mp4) · [Known board, installed](board-0-installed/) and [trial](board-0-trial/) · [Fresh board, installed](board-1-installed/) and [trial](board-1-trial/) · [All four scorecards](results.json)

On the known board the trial’s first 143 pictures and all 35 controls through the last push matched its earlier run. Frame 144 showed the win lettering where the old game had shown four green crates. The installed player matched all 504 pictures through its last push and all 299 controls. It also matched 1,195 of the full minute’s 1,196 pictures. One walking move appeared 50 milliseconds later. [Known-board comparison](results.json) · [Original game’s outcome](../transfer-trial/score.json)

## What changed

The game now checks the original marked goals. Each must hold a parked crate. It also requires at least one goal. The win message, keyboard handling and drawing code come from Tania Rascia’s original game. The notebook never receives the board file. Its inputs are the game pictures and written controls from the public contest gateway. [Original source](https://github.com/taniarascia/sokoban/blob/23ee71c46566506d85445130c78dfae2b6347792/Sokoban.js#L77-L93) · [Fixture adapter](boards.py) · [Rendering checks](check_fixture.mjs)

I used the same two notebooks as in the first crate study. Before opening the second map I registered the first two consecutive entries in the Boxoban test file. Both players got a minute on each board at 1050 × 880. To count a win, the independent checker needs the last loose crate in front of its empty goal, the accepted arrow that pushed it, and the win message on two consecutive frames. All 299 controls must replay. [Registration](https://github.com/lucronn/sdcp/issues/76) · [Frozen notebook digests](../identity.json) · [Original Boxoban data](https://github.com/google-deepmind/boxoban-levels/tree/78011d8c86ad423bfb2e1005012393b4c3c24409) · [Source licenses](../licenses/)

## The four public games

I ran both notebooks separately through the organizer’s July 23 practice configuration for 30 seconds per game. That gives each notebook 149 decisions in racing, maze navigation, mining and space flight. The comparison checks each JPEG digest, control name, control parameters, delivery receipts and practice score. The game observations for the warehouse test and these public games come through the same gateway. [Original public-game receipts](public-games/) · [Four comparisons](public-games.json) · [Selection check](decision.json)

All **596 decision pictures and 596 controls** matched. Both players scored 169 points in racing and 20 points in the maze. The Cavebots pictures showed at least 29 seconds of survival and the space-flight ledger recorded 540 dollars for each player. The organizer's practice output reported a normalized score of zero for every game. These figures come from the local practice recordings.

I selected the crate planner on my Mac. The active sources rebuilt the exact qualified notebook and passed 443 tests. [Mac selection receipt](selection.json) · [Source test output](active-tests.txt) · [Download the selected notebook and reproducible source](https://github.com/lucronn/sdcp/releases/tag/warehouse-goals-player)

I then launched the installed notebook through its usual entry point and played the fresh board again. It won in **11.20 seconds**. All 1,196 pictures and 299 controls matched the qualifying run. [Original post-install game](selected-check/) · [Comparison](decision.json)

## Reproduce the fixture and scorecards

The complete game sources that the gateway served are in the [known-board archive](board-0-source.tar.gz) and [fresh-board archive](board-1-source.tar.gz). Extract one and serve its directory with a local web server to play the same layout. Run `python fixtures.py` to verify every file against its manifest and exercise the real win renderer on both maps.

For each board, supply the organizer ZIP, the pinned Sokoban source directory and the Boxoban file `unfiltered/test/000.txt`. Use the map number 0 or 1 and new output paths.

```sh
python boards.py ORGANIZER_ZIP SOKOBAN_DIR 000.txt NEW_SOURCE_DIR NEW_KIT_DIR 1
node check_fixture.mjs NEW_SOURCE_DIR/original
```

Use the [practice runner](../../unfamiliar-paddle/play.py) with the new kit, game key `board-1` and `--minutes 1 --day 2026-12-21`. The [game recorder](../record_game.py) reruns the served notebook with its original observations. Run `python results.py --check` from this folder with Python 3.12, Pillow and NumPy to open the four original archives, check the pictures and receipts and compare both versions of the known board. [Original fixture](fixture-0.json) · [Fresh fixture](fixture-1.json) · [Picture checker](../score.py)

With Polars installed, `python decision.py --check` also reads both circuits’ organizer Parquet files, checks every logged control and picture digest, and verifies the selected notebook’s final game.
