# The player counted a piece of the title

On an Ubuntu memory game, SDCP could read “Easy Mode” but never tried to start. The board detector saw five rectangles where it expected four pads. One rectangle enclosed part of the heading. On its 140 × 91 image that rectangle contained just **41 foreground pixels out of 170**. Its center was background. The actual upper-left pad had **386 foreground pixels out of 400**, all connected to its sampled center. [Inspect all five regions on the original picture](https://lucronn.github.io/sdcp/pad-reader/) · [Source change](player.patch)

The revised player accepts a pad when the center sits on a connected foreground region that covers a majority of the box and reaches all four sides. A separate filled fifth control, a clipped pad or a missing center still prevents a start. The same code measures all four positions again after the menu closes and the board moves. [Installed boundary tests](test_painted_interior.py) · [All 840 installed tests](installed-tests.txt)

## When the picture stays the same

The clipped control delivered **596 identical JPEG pictures in 30 seconds**. Both builds skipped every turn. The old player checked the board 596 times. The new player remembered the failed measurement and checked it once. I replayed the original Ubuntu packets on the Mac in six fresh processes per build, alternating the order. Median CPU time inside the full player callback over all 149 decisions fell from **355 ms to 7 ms**. The game clock still ran for 30 seconds. [Counts and all CPU samples](replay.json) · [Replay code](replay.py)

I also covered each pad in turn on a copy of the original Mac and Ubuntu openings, then restored the untouched picture. In all eight cases the revised player waited while a pad was covered, measured the first distinct complete picture, and clicked the requested button after seeing it stay complete. These were constructed transitions using real opening photographs. The normal games below ran through the organizer. [All eight transitions and both builds’ decisions](opening-pixels.json) · [How the pictures were constructed](opening_pixels.py)

On five previously recorded games the revised notebook reproduced every original decision across **745 turns**. Those recordings included two other authors’ memory games, a full replay, a single new light and an ambiguous sequence. [Control reproductions](replay.json) · [Three controlled recordings](https://github.com/lucronn/sdcp/releases/download/independent-memory-modes/mac-regression.tar.xz) · [First author](https://github.com/lucronn/sdcp/releases/download/one-new-light/fresh.tar.xz) · [Second author](https://github.com/lucronn/sdcp/releases/download/one-new-light/transfer.tar.xz)

## What changed in games

Each cell counts rounds the game visibly accepted in 30 seconds. “Earlier” is the immediate parent of the revised notebook. Each comparison starts on the same recorded opening with the same seed. The December and January layouts were reserved for fresh tests. [Mac cameras and acknowledged clicks](results-mac.json) · [Ubuntu cameras and acknowledged clicks](results-ubuntu.json)

| Independent game | Mac earlier → revised | Ubuntu earlier → revised |
| --- | ---: | ---: |
| November Easy | 6 → 6 | 0 → 6 |
| November Hard | 7 → 7 | 0 → 7 |
| December Easy | 6 → 6 | 6 → 6 |
| December Hard | 7 → 7 | 7 → 7 |
| January Easy | 0 → 6 | 0 → 6 |
| January Hard | 0 → 7 | 0 → 7 |

On the original Ubuntu Easy layout, the revision returned the correct first click in **80 ms**. On the fresh January layout both earlier notebooks stayed on the menu in both modes on both hosts. The revision finished all eight fresh host and mode runs with at least six rounds confirmed. The currently selected practice notebook scored zero on all eight. The immediate parent tied the revision on the four December runs, so the wider requirement for replacing the selected notebook remains unmet. [Frozen release rule](registration.md) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/download/painted-pad-interiors/sdcp-contest.ipynb)

All 40 short games delivered all 596 pictures and 149 decisions. On both hosts the player withheld the second answer to the ambiguous repeated flash. It sent zero clicks on the clipped board. Across the 148 callbacks after that board first appeared, median live reply time fell from **5.77 to 2.12 ms on Mac**, and **8.71 to 2.41 ms on Ubuntu**. [Native Ubuntu runs](https://github.com/lucronn/sdcp/actions/runs/51662539460) · [Scoring code](compare.py)

## One flash, seventeen clicks

I gave the same two frozen notebooks two minutes on the original Ubuntu layout. The older build stayed on the menu in both modes. The revision completed **14 Easy rounds and 17 Hard rounds**, exceeding the target of twelve in each. On the last verified Easy round the game showed all 14 pads. On the last verified Hard round it flashed blue once. The player recalled the first sixteen pads, added blue, and the game accepted all seventeen clicks. Level 18 appeared at 1:52.7. Each of the four runs recorded all 2,396 camera frames and 599 decisions. [Watch from the final Hard cue](https://lucronn.github.io/sdcp/#replay-38a7b498b27f6406?t=100) · [Every cue, click and visible response](results-endurance.json) · [Original Easy cameras](https://github.com/lucronn/sdcp/releases/download/painted-pad-interiors/ubuntu-endurance-easy.tar.xz) · [Original Hard cameras](https://github.com/lucronn/sdcp/releases/download/painted-pad-interiors/ubuntu-endurance-hard.tar.xz)

The earlier build already had sequence memory. This change lets it recognize the opening board and put that memory to use. The longer study used a known opening and a longer clock. [Original sequence-memory study](https://github.com/lucronn/sdcp/tree/main/benchmarks/four-color-memory/one-new-light/selection) · [Two-minute native Ubuntu runs](https://github.com/lucronn/sdcp/actions/runs/51663437401)

## Organizer practice checks

In the organizer’s four standard practice games, the revision and the selected notebook returned identical controls and received identical decision pictures on every turn, **596 of 596 on Mac and 596 of 596 on Ubuntu**. Both Ubuntu offline save layouts ran all 27 cells, loaded six compiled helpers and wrote the expected placeholder parquet row. These runs measure practice behavior and save compatibility. [Mac circuit](stock-mac.json) · [Ubuntu circuit](stock-ubuntu.json) · [Offline save records](stock-saves-ubuntu.json)

## Reproduce

The [experimental release](https://github.com/lucronn/sdcp/releases/tag/painted-pad-interiors) contains the runnable notebook, source package and original game archives. Download one host’s eight short game archives, extract them together, and run `python compare.py RECORDINGS --host mac` or `--host ubuntu` in this directory with Pillow installed. To reproduce the longer study, extract the two Ubuntu endurance archives together into a separate directory and run `python endurance.py LONG_RECORDINGS`. Each completed round requires original camera flashes, acknowledged clicks on the pictured pads, visible echoes and a sustained following level. [Original short protocol](https://github.com/lucronn/sdcp/blob/925a1539fa85ef6c0cc3133fa87358a9fc528d3e/benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/registration.md) · [Two-minute target recorded before play](https://github.com/lucronn/sdcp/blob/dc6edae563bb60d9960886b16e13e8de1e2d570a/benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/endurance.md) · [Notebook identities](builds.json) · [Archive checksums](archives.json)
