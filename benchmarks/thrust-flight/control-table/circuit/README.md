# Four games in stock order

The table reader cleared eight gates on two flight courses where the release stayed on the menu. In its first four-game test, a 186 ms reply preceded a missed turn. Running the fourth game alone gave both versions all 149 turns. [Original flight results and receipts](../)

I ran the same four games with the released notebook and the new table reader, once with detailed timing and once under ordinary practice settings. The organizer received **2,354 of 2,384 scheduled replies**. 1,860 controls matched the previous complete run. I kept the previous release. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-b129b7618d59075e) · [Registered conditions](https://github.com/lucronn/sdcp/issues/125)

## Scheduled replies

Each game offered 149 turns. Each row is one notebook process playing the four games in order.

| Notebook | Off Line | Blarglike | Cavebots | Asteroid Capitalist | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Released, timed | 149 | 130 | 145 | 148 | 572 / 596 |
| Trial, timed | 149 | 149 | 149 | 148 | 595 / 596 |
| Trial, ordinary | 149 | 146 | 149 | 147 | 591 / 596 |
| Released, ordinary | 149 | 149 | 149 | 149 | 596 / 596 |

6 of 16 games differed from the complete reference on at least one qualification check. The checks cover controls, camera digests, scores, input acknowledgments and timing. [Per-game results](results.json)

Both notebooks used the same maze player. In the timed maze the released notebook answered 130 turns and reached 9 points. The trial answered 149 and reached 20 points. At 3.2 seconds they chose the same move on identical pictures. The reply took 197 ms for the release and 20 ms for the trial. Only the trial received the turn at 3.4 seconds. [See both photographed scores](https://lucronn.github.io/sdcp/#replay-b129b7618d59075e?t=6)

## The turn after the original delay

| Notebook | Fourth game at 19.2 s | Following turn |
| --- | ---: | --- |
| Released, timed | 6.937 ms | Received |
| Trial, timed | 41.392 ms | Received |
| Trial, ordinary | 22.108 ms | Received |
| Released, ordinary | 18.450 ms | Received |

All four runs received the turn that went missing in the original test. The longest measured reply immediately before a gap took 540.3 ms in Blarglike (released, timed, game time 23.0 seconds). Request preparation used 1.8 ms, delivery to the notebook 68.7 ms, the notebook itself 468.1 ms and the return 1.7 ms. The notebook thread used 17.7 ms of CPU time during its interval. Each game ran for 30 seconds of game time on one Mac. The original 186 ms reply has only a total time, so its cause is still unknown. [Jump to the clocks](https://lucronn.github.io/sdcp/#replay-b129b7618d59075e?t=16)

All 23 timed replies that preceded a gap spent more than their deadline outside the decision thread’s CPU work. On nine, preparation, delivery and return alone exceeded the deadline. [How the organizer counts missed turns](../../../decision-timing/decision-grid/)

## Outcomes read from the game pictures

| Notebook | Off Line | Blarglike | Cavebots | Asteroid Capitalist |
| --- | --- | --- | --- | --- |
| Released, timed | 169 points | 9 points | ≥ 20.4 seconds | 540 dollars |
| Trial, timed | 169 points | 20 points | ≥ 29.0 seconds | 550 dollars |
| Trial, ordinary | 169 points | 20 points | ≥ 29.0 seconds | 630 dollars |
| Released, ordinary | 169 points | 20 points | ≥ 29.0 seconds | 540 dollars |

Cavebots reports the longest confirmed stretch of active play. Asteroid Capitalist adds the earnings confirmed across lives. The results file includes the organizer’s raw and saved scores separately. [Download the records and original opening pictures](https://github.com/lucronn/sdcp/releases/tag/table-reader-circuits) · [Release decision](selection.json)

## The same pair on Linux

On the fresh Linux worker the release answered **596 of 596** turns and the trial answered **596 of 596**. The two runs matched on 596 controls and 596 decision pictures.

| Game | Released replies | Trial replies | Matching pictures | On-screen outcome, released / trial |
| --- | ---: | ---: | ---: | --- |
| Off Line | 149 | 149 | 149 | 169 / 169 points |
| Blarglike | 149 | 149 | 149 | 20 / 20 points |
| Cavebots | 149 | 149 | 149 | ≥ 29.0 / ≥ 29.0 seconds |
| Asteroid Capitalist | 149 | 149 | 149 | 540 / 540 dollars |

The racing recorder originally confirmed 119 at turn 108 and lost the remaining scores. A later recording reproduced the exact final camera JPEG from both runs. It shows 169. The original receipts keep what the recorder read at the time. [Recovered picture and comparison](../../../racing-health/linux-scoreboard/) · [Original records](https://github.com/lucronn/sdcp/releases/tag/stock-linux-table-pair) · [Hosted run](https://github.com/lucronn/sdcp/actions/runs/51020240504) · [Reply-by-reply measurements](linux-results.json)

## Reproduce

Use Python 3.12 with Pillow, Polars, NumPy, ffmpeg, zstd and patch. From this directory, run `python verify_circuits.py /tmp/sdcp-circuit-check`. The verifier downloads both frozen notebooks and the original recordings, rebuilds them, recalculates the scores and clock intervals, and decodes the replay against the source images. [Verification workflow](../../../../.github/workflows/thrust-flight.yml)

To inspect another saved practice game, run `python measure_circuits.py --game /path/to/games/blarglike`. It reads the actual frame rate and cadence, counts gaps between observed turns and derives deadlines from the organizer’s receipts. If the game recorded mapped clocks, it also reports how much time passed outside the notebook’s callback and its decision thread’s CPU work. Both ordinary practice logs and compressed evidence archives are supported.
