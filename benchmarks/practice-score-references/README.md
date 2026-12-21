# What the practice score file missed

The organizer's local gateway saved four zeroes. The race screen showed 3,537 points and the maze showed 9,102. I added an offline scorecard that reads the recorded outcome, applies the public reference rule and keeps the gateway's original answer beside it. [Watch the comparison](practice-score-replay.mp4) · [Registered test](registration.md) · [Experiment record](https://github.com/lucronn/sdcp/issues/83)

## Four games of ten minutes each

The archived player answered all **11,996 scheduled decisions**. The date printed on its maze was January 1, 2026. These are local practice comparisons. The downloaded kit supplied no raw scores for a leaderboard comparison. [Original run, photographs and Parquet file](../submission-output/public-roster/mac-public.tar.xz) · [Recomputed scorecard](archive.json) · [Four organizer reference rules](organizer.json)

| Game | Observed | Public reference | Portion of reference after applying the public rule |
| --- | ---: | ---: | ---: |
| Off Line | 3,537 points | 781 | 100% |
| Blarglike | 9,102 points | 902 | 100% |
| Cavebots | At least 599 whole seconds | 600 | At least 99.83% |
| Asteroid Capitalist, best single balance | $3,150 | $5,760 | 54.69% |
| Asteroid Capitalist, sum across lives | $10,540 | $5,760 | 100% |

The flight earned $3,150, $2,340, $2,450, $2,070 and $530. The last life was still going. Its final picture showed $540, but only $530 could be corroborated before time ran out. The best single life left $2,610 to reach the reference. The four-game average comes to at least **88.63%** with the best flight balance and at least **99.96%** with the sum. Both interpretations include the same Cavebots minimum. The missing host score leaves the choice between the two flight readings unresolved.

The four public metrics reward larger values and cap each comparison at 100%. Blarglike also subtracts the one-point floor from both score and reference. The runner uses the organizer's own `floor_of`, `normalize` and `aggregate`. The independent verifier calculates the same numbers again from the game evidence. It checks the stored cash readings against each restart, rereads the original score pictures and verifies both endpoints of the Cavebots interval.

## The September 14 board

On the September 14 maze the selected notebook answered **2,999 of 2,999 decisions**. Eight attempts reached the seventh floor and ran out of charge there. Four tied at 84 points. The ninth attempt was on floor six with 26 charge and 66 points when time ran out. Across all ten minutes the best result was **84 points**, which comes to **9.21%** under the 902-point reference rule. The archived January maze used a different board and notebook. [Fourth attempt at zero charge](floor-seven.jpg) · [Original September pictures and turns](september-maze.tar.xz) · [Reference reading](september-maze.json) · [Every attempt](comparison.json) · [Floor-seven follow-up](https://github.com/lucronn/sdcp/issues/84)

On a new 30-second run in each of the four games, the selected notebook answered all **596 decisions**. The screens showed **169 race points, 25 maze points, at least 29 seconds of cave survival and $540 in one flight**. Every raw gateway reading was missing and every Parquet score was zero. The updated runner and a separate pass over its saved receipts produced identical comparisons. [Four-game scorecard](september-circuit.json) · [Original short games and film frames](september-circuit.tar.xz)

The short maze matched the ten-minute maze on all 149 overlapping pictures and controls. A separate 12-second race through the single-game entry point scored 66 and matched all 59 overlapping pictures and controls from the circuit. The Mac practice suite passed 470 tests with the organizer kit installed. [Paired checks](comparison.json) · [Single-game scorecard](single-race.json) · [Original short race](single-race.tar.xz) · [Verification output](verification.txt)

## Reproduce the measurement

Use Python 3.12 or newer. Run these commands in this benchmark directory. The installer checks the published source archive before applying the recorder patch. A fresh build of the participant notebook has SHA-256 `83d1f80ffa29853c51b1d9dd62fc673c6b021e6e684957a10cfda8d204f94b0e`. [Selected notebook and original practice source](https://github.com/lucronn/sdcp/releases/tag/paddle-command-clock) · [CI runs](https://github.com/lucronn/sdcp/actions/workflows/practice-score-references.yml)

```sh
curl -fL -o practice-source.tar.gz https://github.com/lucronn/sdcp/releases/download/paddle-command-clock/practice-source.tar.gz
python3 prepare.py practice-source.tar.gz practice-source
python3 -m venv .venv
.venv/bin/pip install numpy Pillow polars
.venv/bin/python verify.py --source practice-source
.venv/bin/python compare.py
```

To check the recorded numbers against the original SDK, add `--official /path/to/generalist-gaming-agent.zip` to the verifier. It also tests a missing observation, zero, the maze floor, its reference and its upper cap. To recompute a different saved receipt, run `practice-source/practice_scores.py RUN --official /path/to/generalist-gaming-agent.zip` with the same Python environment. The command reads the supplied receipt and prints the report.

The updated `practice_notebook.py` writes the same reference comparison when a normal game finishes. A multi-game run also writes the two four-game means when all readings and budgets qualify. Unknown metrics and missing observations stay unavailable. The short and long games keep their separate budgets. The practice reporter runs outside the participant notebook.

To render the 25.5-second film again, run `.venv/bin/python film.py replay.mp4` with FFmpeg installed and the checkout's `site/fonts` directory present. The first scene uses the short circuit's delivered pictures at game time. The flight scene uses the archived balances and fourth end card. The final scene uses time-stamped stills from the fresh long maze.
