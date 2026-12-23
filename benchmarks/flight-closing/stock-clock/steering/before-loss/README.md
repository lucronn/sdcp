# Reversing one turn before the first ship loss

The practice runner reversed one movement command on a picture chosen from a previous loss. The released notebook then continued playing. Each game lasted 120 seconds.

| Course | Player | First loss | Total cash | Best game | Ships left | Restarts |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Stock | Released | 57.8 s | $2,190 | $2,190 | 5 | 0 |
| Stock | One turn reversed | 58.6 s | $2,420 | $2,420 | 6 | 0 |
| Second | Released | 22.0 s | $2,110 | $1,670 | 6 | 1 |
| Second | One turn reversed | 59.6 s | $2,190 | $2,190 | 2 | 0 |

All 599 replies in each arm reached the organizer. The direction keys were the only changed fields at the intervention. The full camera and controls matched through the preceding decision, and the camera still matched at the changed turn. Subsequent controls came from the released notebook reacting to the new pictures. Each reported loss has two original pictures on each side of the count change. The organizer returned no raw score. The amounts above are the cash shown inside the game.

An initial stock launcher invocation exited before the game started because it imported the organizer before the practice runner set its dataset path. It delivered zero pictures or controls. The corrected runner handled both recorded first games.

Run `python restore.py CACHE_DIRECTORY` to download the archive, reconstruct both scorecards and check all 39 earlier loss windows. Use Python 3.12 or later, Pillow 13.0.0, Polars 2.2.0 and tar with zstd support. [Registered decision pictures](registration.md) · [Per-turn scorecard](results.json) · [Preceding movement windows](windows.json) · [Recording downloads](downloads.json)

## One earlier turn before the ship disappears

Reversing one movement 0.4 seconds before a recorded ship loss moved the first loss from **57.8 to 58.6 seconds** on stock and **22.0 to 59.6 seconds** on the second course. Across the two-minute runs the released player earned **$4,300** and the altered runs earned **$4,610** in pictured game cash. Both turns were picked from earlier recordings. A live player still needs a visible cue to choose them. [Four complete games and pictured results](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/before-loss/README.md) · [Original camera downloads](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials) [Watch the game cameras](one-earlier-turn.mp4#t=0.1)
