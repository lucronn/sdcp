# Why this player became the practice download

At 12.2 seconds on a new Frogger course, both players had received the same 244 pictures. The old player jumped because its center would land in the opening. The revised player checked where both edges of the frog would land as the log moved. It waited. The old player finished with zero frogs home and the new one with two. [Watch the two moves](https://lucronn.github.io/sdcp/#replay-fc8ff1db53b8aea0) · [Read the change to the player](../player.patch)

![The old frog overlaps the left wall by eight pixels. The revised frog clears the opening by eleven.](landing.png)

The photo in each panel is 0.35 seconds after that player jumped. The opening spans x = 410 to 458 in the original camera. The old frog overlapped the wall by **8 pixels**. Waiting one turn brought the revised frog **11 pixels inside**. The next two pictures agreed that its bay was occupied. Run `python landing.py PREVIOUS_CAMERA SELECTED_CAMERA --image landing.png` with the two restored January cameras to reproduce the figure and positions. [Original frame hashes and measurements](landing.json) · [Restore the cameras](../#reproduce-the-river-recordings)

| Frogs home in 90 seconds | Previous download | This download |
| --- | ---: | ---: |
| January, new course | 0 | 2 |
| February, new course | 1 | 1 |
| March, new course | 1 | 4 |
| June, known course | 2 | 5 |

Each notebook played each course independently and received all 449 scheduled turns. On February all 1,796 camera pictures and every action matched. On the other courses the pictures matched up to and including the first different decision. The player's counts come from occupied bays on the game screen. A separate experiment reconstructed parts of a log hidden by the frog from earlier pictures. The player in these games used its current view of the log for support. [All eight endings](../outcomes.png) · [Course registration](../registration.md) · [Per-game measurements](../results.json)

## Full game clocks

The originally selected river notebook also ran a full ten-minute-per-game Linux circuit on two native workers. Both finished Off Line. The other three games stopped early on both hosts. Across all eight games the player supplied 19,693 of 19,694 reachable decisions. The full-clock test froze this notebook before the road-planner release. [Original scores, game clocks and measured CPU](stock-clock/)

## Did the four standard games change?

Both notebooks independently played Off Line, Blarglike, Cavebots and Asteroid Capitalist for 30 seconds per game. All 596 controls, 596 camera hashes and four pictured scores matched on Mac. The same comparison had already passed on Ubuntu. These are short organizer practice runs. Ranked performance for this release remains unmeasured. [Mac measurements](mac-stock.json) · [Ubuntu measurements](../ubuntu-stock.json) · [Mac original receipts](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/mac-stock-receipts.zip) · [Ubuntu original receipts](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/ubuntu-stock-receipts.tar.zst)

Extract the Mac receipts and run `python check_mac.py /path/to/extracted-receipts` from this directory with the practice Python environment. The comparison reads the organizer output, saved scores, frame-numbered inputs and original score pictures from each run.

## What the ordinary practice link ran

A new Mac workspace and the existing one both installed the same public notebook. A second check in each found the same bytes. Launching the existing link on Off Line repeated all 149 moves, all 149 camera hashes and the pictured 168-point score. [Both local installs](registry.json) · [Mac race](workspace-race.json) · [Original Mac receipts](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/workspace-entry-mac.zip)

On a fresh Ubuntu worker the public link rebuilt the same notebook, ran all 26 cells in both organizer save layouts and compiled six native helpers in each. One participant then answered **596 of 596 scheduled turns** in the four 30-second games with zero callback errors. [Ubuntu report](ubuntu-entry.json) · [Hosted workflow](https://github.com/lucronn/sdcp/actions/runs/51617465768) · [Original Ubuntu receipts and saves](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/selected-entry-ubuntu.zip)

## Rebuild the download

The public notebook and source archive rebuilt byte for byte in two clean Mac directories. Each build compiled six native helpers and passed 802 tests. A separate install downloaded the published archive, verified 102 organizer files and rebuilt the published notebook. [Download the notebook](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/sdcp-contest.ipynb) · [Download its source](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/practice-source.tar.gz) · [File hashes](package.json) · [Installed tests](installed-tests.txt) · [Clean download check](download.json)

With the practice Python environment and an extracted organizer kit, run the following from this directory. The input archive is the version of the practice runner immediately before this change. [Parent source archive](https://github.com/lucronn/sdcp/releases/download/ordinary-missed-reply-clocks/practice-source-v2.tar.gz)

```sh
python package.py practice-source-v2.tar.gz /path/to/organizer-kit new-build
```
