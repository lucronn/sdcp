# Can the shortcut win on another board?

The new player scored 45 against 36 on the November 28 practice maze. That board supplied the idea for the shortcut. I picked the next four unused practice dates for a separate test.

- Play November 29, November 30, December 1 and December 2, 2035. Use the [registered dates and roles](series.json) and keep the first four-minute game from each notebook on each date. Each role gets its own Ubuntu 24.04 job.
- Use the [selected notebook](../../ring-stacking/brief/selection.json) and the [November 28 candidate](candidate.json). Require the installed tests (1,031 and 1,039) and the 102 organizer files. The trial uses the exact notebook that scored 45.
- Check the seed, photographed opening, rendered frames, score images, clean input, all 1,199 replies and the 1,198 following acknowledgments per game. Require matching JPEGs up to and including the first changed reply. If every move matches, require all pictures and the best scores to match.
- Count when the shortcut guides a move and when it changes the ordinary choice. Check each game against its own camera after any change.
- Advance to the remaining qualification checks only with at least one higher pictured peak and zero lower peaks. Keep failures and incomplete clocks. All four boards count. The original November 28 game sits outside this test.

## Four ties

On November 28 the shortcut saved a chase. Across the next four boards, **every command and every picture matched** the current notebook. That includes all five restarts per player. The player never found a chase that met the conditions for a shortcut. I kept the current notebook.

| Practice date | Current | Shortcut | Restarts per player | Matching pictures |
| --- | ---: | ---: | ---: | ---: |
| November 29 | 360 | 360 | 2 | 1,199 |
| November 30 | 1,392 | 1,392 | 1 | 1,199 |
| December 1 | 195 | 195 | 2 | 1,199 |
| December 2 | 1,598 | 1,598 | 0 | 1,199 |

[All four comparisons](series-results.json) · [Original registration](https://github.com/lucronn/sdcp/blob/e4ecf6e223ac739db43d87710a5375da32308381/benchmarks/maze-reserves/return-intercept/fresh-boards.md) · [Issue 320](https://github.com/lucronn/sdcp/issues/320)

## Why I stopped on floor 13

December 1 was the weakest board. On the second attempt the current player reached floor 12 with 28 charge and 15 nutrients. It took 39 moves, collected two batteries and arrived on floor 13 with one charge. The nearest battery was nine steps away. It ran out of charge 0.4 seconds later and restarted.

I checked the shortest routes for every possible combination of the three visible batteries on floor 12. A battery adds five charge and saves the one a normal move would cost. Two batteries on a 39-move route leave **28 + 12 − 39 = 1**. Getting all three takes at least 45 moves. That leaves **28 + 18 − 45 = 1**. Even giving the player full credit for each battery, one is the limit for that opening with no flower catches.

To make it farther, the player needs to bring more charge into floor 12 or catch a flower on the way across. [Route calculation](station_limit.py) · [Measured moves, pictures and distances](station-limit.json)

## How I checked the eight games

I kept the first game for every date and player. The November 29 current player timed out downloading the organizer kit. The game step was skipped. I reran that job alone and checked that the other seven jobs kept their original runner and timestamps. [Setup failure](https://github.com/lucronn/sdcp/actions/runs/52103509458/job/161109734988) · [Retry](https://github.com/lucronn/sdcp/actions/runs/52103509458/job/161114262287) · [Run](https://github.com/lucronn/sdcp/actions/runs/52103509458)

The organizer supplied seed 1899057164 for every game. I compared the photographed walls in each opening to tell the four layouts apart. Both players started on the same board within each pair. I checked each installed package, all 102 organizer files and the two suites, 1,031 tests for the current player and 1,039 for the trial.

I replayed all 9,592 commands from the recorded images and checked 9,584 following receipts. The last command of each game has no later picture. [Archive index and installation checks](series-archives.json) · [Cameras and game records](https://github.com/lucronn/sdcp/releases/tag/maze-return-intercept)

Follow the [installation instructions](README.md) for both notebooks. Use the current installation as `parent/installed` and the November 28 build as `trial/installed`. From this directory run

```sh
python -B fresh.py assets kit parent/installed trial/installed > checked.json
diff -u series-results.json checked.json
python -B station_limit.py assets > bounds.json
diff -u station-limit.json bounds.json
```
