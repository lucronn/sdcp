# Opening the image reader before the first maze move

I moved the image reader’s setup to before the game clock starts. Across three paired maze openings, the first decision was 43% shorter on Mac and 42% shorter on Ubuntu. The full wait for that move was 22% shorter on Mac and 20% shorter on Ubuntu.

With the timing recorder switched off, the first reply went from 10.5 to 9.0 ms on Mac and from 30.9 to 26.1 ms on Ubuntu. The change passed the two-host timing test. I selected this notebook for contest practice after both players made the same 596 moves across all four standard games on each host. Ubuntu also passed both notebook save layouts. [Mac games](mac-stock.json) · [Ubuntu games and saves](ubuntu-stock.json) · [Release decision](qualification.json) A fresh Ubuntu runner installed the selected download, rebuilt it byte for byte, answered all 596 turns across four standard games and verified both save layouts. [Native rehearsal](public-rehearsal.json)

The capture comparison saved the ordinary camera and then the same notebook with timing enabled, in alternating order. It retained **708 of 708** scheduled replies across 12 starts. **354 of 354** paired observations matched byte for byte. The first replies ranged from 10.7 to 57.4 ms. The raw journals divide each timed reply into request preparation, dispatch to the player, the player’s decision and its return to the organizer.

The reader experiment ran 16 starts. The players answered **944 of 944** turns. The two recordings matched on **472 of 472** scheduled pictures and **472 of 472** scheduled moves. The organizer ran at 20 frames per second, requesting a move every four frames. The browser date changed between boards and was identical within each pair. Player order alternated and was reversed between hosts.

| Host and practice start | First decision, current → early (ms) | Whole first reply, current → early (ms) | Replies, current / early |
|---|---:|---:|---:|
| Mac, August | 5.64 → 3.63 | 10.67 → 10.29 | 59 / 59 |
| Mac, January | 6.04 → 3.44 | 12.33 → 9.56 | 59 / 59 |
| Mac, May | 6.10 → 3.42 | 12.71 → 9.15 | 59 / 59 |
| Mac, July (timing off) | — | 10.50 → 9.01 | 59 / 59 |
| Ubuntu, August | 8.91 → 4.73 | 26.69 → 21.48 | 59 / 59 |
| Ubuntu, January | 10.81 → 6.23 | 30.01 → 24.04 | 59 / 59 |
| Ubuntu, May | 10.09 → 6.24 | 28.63 → 23.27 | 59 / 59 |
| Ubuntu, July (timing off) | — | 30.92 → 26.07 | 59 / 59 |

The speed test required all 59 replies and the same opening picture and move in every pair. On each host, the median of the three paired reductions had to reach 15% inside the player and 10% for the whole reply. The fourth pair had to be faster with timing off. This measures when the game gets its first move. Starting the image reader also consumes time before the game begins.

## Where the setup time went

Ten fresh process pairs per host replayed frames 4 and 12 from the archived January control, the first two pictures it actually received. All reproduced its original moves. The table gives the median time across those ten pairs. The combined column measures each constructor and both decisions together before taking the median.

| Host | Player | Constructor (ms) | First decision (ms) | Second decision (ms) | Combined (ms) |
|---|---|---:|---:|---:|---:|
| Mac | Current | 0.07 | 6.56 | 9.82 | 17.09 |
| Mac | Early reader | 2.46 | 4.36 | 10.55 | 17.31 |
| Ubuntu | Current | 0.15 | 10.92 | 20.58 | 31.64 |
| Ubuntu | Early reader | 4.00 | 6.89 | 20.41 | 31.27 |

The old 206 ms and 415 ms replies have no internal timing record. Their cause remains open. [Dedicated January control](../../../maze-control-clock/last-stairs/current-notebook/flower-then-stairs/january-repeats.json)

## Check the recordings

[Watch the replay](https://lucronn.github.io/sdcp/#replay-8c67781e4250cf78) · [Download all original camera pairs](https://github.com/lucronn/sdcp/releases/tag/maze-opening-clocks) · [Archive sizes and SHA-256](archives.json) · [Registered timing comparison](https://github.com/lucronn/sdcp/issues/22#issuecomment-8016957012)

[Mac baseline](mac-capture.json) · [Ubuntu baseline](ubuntu-capture.json) · [Mac contestant pairings](mac-comparison.json) · [Ubuntu contestant pairings](ubuntu-comparison.json) · [Mac fresh processes](mac-cold.json) · [Ubuntu fresh processes](ubuntu-cold.json)

From a checkout, use Python 3.12+, zstd and the pinned organizer Python requirements. The restore command fetches the public notebook, rebuilds its exact bytes, checks the original pictures and reconstructs each clock join. Supply a fresh output directory for each host and experiment. Each restore downloads only that group’s archives.

```sh
study=benchmarks/decision-timing/ordinary-practice/maze-opening
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python "$study/restore.py" /tmp/maze-entry /tmp/maze-mac mac comparison
python "$study/restore.py" /tmp/maze-entry /tmp/maze-linux ubuntu capture
```
