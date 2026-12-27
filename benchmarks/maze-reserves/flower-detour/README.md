# One flower for two seconds

The longer route got the flower I wanted. It also got me my lowest score of the three. I kept the [current practice notebook](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions).

[Watch the 42-second Ubuntu comparison](../../../media/practice-demos/maze-flower-detour/one-flower.mp4) · [Game records](results.json) · [Original cameras and trial notebook](https://github.com/lucronn/sdcp/releases/tag/maze-flower-detour) · [Issue 316](https://github.com/lucronn/sdcp/issues/316)

| November 26 practice | First arrival on floor 3 | Nutrients then | Charge then | Best score in four minutes |
| --- | ---: | ---: | ---: | ---: |
| Current notebook | 33.4 s | 4 | 25 | 31 × 43 = 1,333 |
| Earlier trial | 29.0 s | 3 | 26 | 31 × 42 = 1,302 |
| Battery detour | 31.0 s | 4 | 33 | 31 × 41 = 1,271 |

## Where the lead went

At 20 seconds the trials had made the same 99 moves and saw the same picture. The earlier player went up. I changed the route planner to allow one step toward a battery if it could pay for the longer route and improve the chance of catching a flower. It went left. The next landing showed up at 20.4 seconds. The nutrient counter rose at 22.0, the flower disappeared at 22.2 and the battery pickup showed up at 22.8. The new rule changed one move in 1,199 decisions. [First different move](prefix.json) · [Full player replay](trace.json)

The lead lasted through the start of floor 12. Both players saw the same layout, with a flower two tiles to the right. The earlier player had 21 charge and turned right to catch it. With 27 charge the new player went up, down and up again. Both reached floor 13 with 15 nutrients. [Compare the turns](results.json)

On floor 30 both had 41 nutrients, 39 charge, a flower above them and two steps to the stairs. The earlier player had **1.4 seconds** left. It took the flower and reached floor 31 at 239.8. The new player had **1.2 seconds** left. It went straight to the stairs. I gave the exit planner the same visible tiles, counters and proposed move twice. Changing only the clock reproduced both choices. This is where the 31-point gap between the trials appeared. [Replay check](restore.py)

## Evidence and decision

I set the [test conditions](protocol.md) before the run. The trial needed four nutrients on floor 3, a score above 1,302 and at least 1,333. It passed the pickup test and missed both scores. I stopped the comparison at this board.

The installed notebook passed 1,046 tests on Mac and Ubuntu. Both new games used the November 26, 2035 practice board and seed 1899057164. I checked all 1,199 decisions and 1,198 follow-up receipts per game. Every move, recognized board and counter matched across hosts. The controls come from the [earlier Ubuntu games](../nearby-exit/ubuntu-nov26.json). Scores are the highest visible floor times nutrients in four minutes. [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/52093203085) · [Trial files](archives.json) · [Control files](../nearby-exit/archives.json)

## Reproduce

Run from this directory with Python 3.12, the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), GitHub CLI, Zstandard, libjpeg, C and C++ compilers and FFmpeg. Use separate directories for the two releases because both contain an Ubuntu record with the same filename.

```sh
python -B compare.py original macassets ubuntuassets > checked.json
diff -u results.json checked.json
python -B restore.py ubuntu ubuntuassets replay-ubuntu
python -B restore.py mac macassets replay-mac --packages replay-ubuntu/packages
diff -u trace.json replay-ubuntu/trace.json
diff -u trace.json replay-mac/trace.json
python -B movie.py original ubuntuassets one-flower.mp4
```

To rebuild, use the [earlier trial's source archive](https://github.com/lucronn/sdcp/releases/tag/maze-nearby-exit) and run `python -B build.py practice-source.tar.gz replay-ubuntu/packages/trial/kit rebuilt`. [Source change](detour.patch) · [Six boundary tests](test_battery_flower.py) · [Notebook identity](package.json) · [Video frames](film.json)
