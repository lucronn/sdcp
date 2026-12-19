# How much time does the first racing move spend loading pictures?

Both players received the same picture at the start of each pair. They read the racing menu and pressed Space. The original notebook loaded Pillow's image readers when it opened the picture. I moved that setup into the new contestant's constructor, before the organizer starts the game clock. Everything else in the notebook is byte-identical. [One-line change and normal builder](build.py) · [Order and thresholds published before play](protocol.json)

| Host | First move CPU, original → preloaded | Complete reply, original → preloaded | Pairs with lower player CPU |
| --- | ---: | ---: | ---: |
| Mac | 11.13 → 9.08 ms | 14.59 → 14.36 ms | 4 of 4 |
| Linux VM | 15.34 → 7.30 ms | 44.61 → 32.42 ms | 4 of 4 |

Each entry is a median of four fresh processes per player on the July 23 Off Line course. The players alternated which one went first. The CPU reduction was **18.38% on Mac** and **52.41% on Linux**. The predeclared target was 20% on each host. The complete reply includes preparation, transport and time waiting to run. [Every timed start and decision](results.json)

![Paired first-move CPU and complete reply times on both hosts](first-move.png)

All 16 races showed 32 points. The Mac delivered all 116 short-race turns to each player. Linux delivered 115 to the original and all 116 to the trial. The one missing turn was frame 108, five game seconds after the first move. The game had already rendered that frame when it received the previous reply. [Original Linux run](linux/01-parent/episode.json.gz)

## What happened over four games

The trial received **596 of 596 turns on Mac** and **593 of 596 on Linux**. The earlier selected player received 596 and 594 respectively. The trial matched all 596 of the Mac control's pictures and actions. Both players showed 169 racing points, 20 maze points and at least 29 seconds in the Cavebots battle on both hosts. Their flight earnings also matched on each host, at $540 on Mac and $550 on Linux. I kept the selected contestant on both machines because the trial missed the full-delivery requirement. [Mac circuit](mac/ordinary/results.json) · [Linux circuit](linux/ordinary/results.json) · [Installed contestant on each host](registry.json)

The Linux race missed one turn 15.4 game seconds in. Of the 146 ms spent on the preceding reply, 124 ms passed after the request was ready and before the player received it. The maze missed turns at 6 and 13 seconds. Its first delayed reply spent 145 ms returning the chosen move. The next spent 147 ms waiting for the player to receive the request. [All three intervals and the two clocks for each](results.json)

The median time from launching practice to the notebook signalling ready went from 791 to 792 ms on Mac and from 6.19 to 5.10 s on Linux. That interval includes starting the process. [Original startup timestamps](results.json)

A separate replay sent each fresh player the organizer's original opening request. On Linux the original spent 7.96 ms of CPU registering image formats during its first move. The trial did that work in 4.17 ms during construction. On Mac those figures were 2.47 and 2.30 ms. On both hosts the two players registered the same six formats, and the new player's first move added zero. Both builds also passed all 346 project tests per host and reproduced 510 decisions from three recorded puzzle games. [Separate replay timings and checks](support.json)

## Check the measurements

Run `python check.py` with Pillow, NumPy and Polars to verify the races and four-game circuits. Run `python verify_support.py` to check the two builds, puzzle replays, profiling records and installed notebook identities. With Matplotlib installed, `python plot.py results.json first-move.png` rebuilds the figure. The timing evidence includes the original participant and gateway clocks. The practice outcomes use the visible game displays.
