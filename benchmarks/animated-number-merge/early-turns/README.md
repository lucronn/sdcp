# Choosing an arrow while 2048 is still moving

At **35.0 seconds** in the first recording, the tiles were still sliding up. There were six places a new 2 or 4 could land. The planner chose Right on all twelve possible boards. At **35.2 seconds**, the live player saw the settled grid and pressed Right. [Watch the 13-second replay](two-tenths.mp4)

| Saved six-minute game | Turns replayed exactly | Arrows calculable 200 ms earlier | Matched the following live arrow |
| --- | ---: | ---: | ---: |
| First board | 1,799 | 26 | 26 |
| Second board | 1,799 | 28 | 28 |

The trial checked that the game had acknowledged the preceding arrow. On the next picture it looked for the moving tile’s color at four points across the gap into an empty square. It required the board’s corners to stay in place. It checked every possible new tile and waited whenever the answers differed. During this replay I recorded its choice and sent the original control. That kept all 3,598 inputs identical to the real games. [First game decisions](shadow-first.json) · [Second game decisions](shadow-second.json) · [Replay instrumentation](trace.py) · [Frozen change](early.patch)

I registered a fresh six-minute comparison before playing a third board. The new notebook passed 416 source tests and the grid-recovery player passed 412. The live trial checks what happens when the earlier arrow is actually sent. [Registered score and delivery criteria](https://github.com/lucronn/sdcp/issues/70#issuecomment-7902574172) · [Notebook fingerprint](https://github.com/lucronn/sdcp/issues/70#issuecomment-7902645970)

To reproduce the saved-game result, prepare the [organizer kit and original game archives](../README.md), including the [second repaired game](../second-board/README.md). From this directory run the following commands with the benchmark’s Python environment.

```sh
python frozen.py /tmp/early-player
PYTHONPATH=/tmp/early-player python -m unittest discover -s . -p 'test_early_merge.py'
python trace.py /tmp/first-recovery /tmp/merge-kit /tmp/early-player ../recovery --shadow > /tmp/shadow-first.json
python trace.py /tmp/second-recovery /tmp/merge-kit /tmp/early-player ../second-board/recovery --shadow > /tmp/shadow-second.json
diff -u shadow-first.json /tmp/shadow-first.json
diff -u shadow-second.json /tmp/shadow-second.json
python shadow_film.py /tmp/first-recovery /tmp/two-tenths.mp4
```

## Nine more arrows in the same six minutes

At **30.8 seconds**, the two players saw the same moving tiles. The grid-recovery player waited. The early-arrow trial pressed Right. The grid player pressed Right 200 ms later, when the tiles had settled. Their first **675 arrow directions matched in order**. The trial got through them four seconds sooner and sent nine more before the six-minute clock ran out. [Watch the comparison](nine-more-arrows.mp4) · [First different controls on identical pictures](comparison.json)

| Six-minute game on Mac | First pictured score of at least 4,000 | At least 8,000 | Final pictured score | Arrows sent | Turns answered |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previously installed | 2:45.0 | Never reached | [4,736](installed/finish.jpg) | 365 | 1,799 / 1,799 |
| Grid recovery | 2:45.0 | 4:32.0 | [11,308](recovery/finish.jpg) | 675 | 1,799 / 1,799 |
| Early-arrow trial | 2:43.2 | 4:28.6 | [11,400](early/finish.jpg) | 684 | 1,799 / 1,799 |

All three played on seed `3513622990`. The two faster players both reached a 1,024 tile. I read the printed SCORE and BEST boxes and required them to agree. The gateway returned no numeric score for this practice game. [Installed score readings](installed/score-readings.json) · [Grid-recovery readings](recovery/score-readings.json) · [Early-arrow readings](early/score-readings.json)

The game acknowledged **22 early arrows**. For each, I checked every recorded picture through the next input or 1.2 seconds, whichever came first. I required two consecutive pictures of the legal result of the first slide and two of the legal result of the early slide, including a new 2 or 4 after each. All 22 passed. There were zero ambiguous or contradicted endpoints. The grid and early players each sent one final ordinary arrow on the last picture. The six-minute clock ended before a following acknowledgement could arrive for those two arrows. [Early controls](early/early-arrows.json) · [Timestamps, tiles and image fingerprints for all 22](early/outcomes.json) · [Pictured-outcome check](outcomes.py)

The grid repair recovered the board twice and beat the previously installed player by **6,572 points**. All three control logs replayed exactly. I installed grid recovery on Mac and rebuilt the selected notebook. The early-arrow trial met its own criteria for another independent board. The early player’s initial launcher invocation was missing the recorder module and stopped before the game opened. I restored the identical recorder used for the other two arms and checked its manifest before starting the single measured run. [Recovered grids](recovery/confirmed-grids.json) · [Selection record](selection.json) · [Both sets of criteria](comparison.json) · [Source tests](source-tests.json)

### Reproduce the live test

The [three complete game archives](https://github.com/lucronn/sdcp/releases/tag/animated-2048-early-turns) include all 5,397 decision pictures with their original timestamps, intervening pictures, controls and organizer receipts. Each archive is standalone. Repeated pictures are stored once by content. To run a new practice, use the [same recorder and organizer kit](../README.md) with the fixed date and explicit seed salt `2026-12-23`. Install the recorder files next to each frozen player as described in the parent study.

To check this result, extract the three release archives into separate directories. Build the frozen players as in the parent study and run the following commands from this directory.

```sh
python verify.py --check
python saved_check.py /tmp/early-player
python check_archive.py early early-timing-early.tar.gz
python trace.py /tmp/early-game /tmp/merge-kit /tmp/early-player early > /tmp/early-arrows.json
python outcomes.py /tmp/early-game early /tmp/installed-player > /tmp/early-outcomes.json
diff -u early/early-arrows.json /tmp/early-arrows.json
diff -u early/outcomes.json /tmp/early-outcomes.json
python live_film.py . early-timing-recovery.tar.gz early-timing-early.tar.gz /tmp/nine-more-arrows.mp4
```
