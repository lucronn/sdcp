# Does leaving earlier help on new boards?

The early step saved 5.2 seconds on the [November 25 practice board](README.md). I used that board to develop the change. I chose to compare the same two notebooks on December 3, 4, 5 and 6, 2035. Each date is a separate practice maze.

- Play the [current notebook](../../ring-stacking/brief/selection.json) and [earlier step](candidate.json) once each on each date. Use the [registered schedule](series.json), independent Ubuntu jobs and the first four minutes. Keep failed clocks. A download failure before the game starts can be retried.
- Check all 102 organizer files and both installed suites, 1,031 tests for the current player and 1,039 for the trial. Require matching seeds and opening layouts within each pair, four distinct starting mazes, 4,800 frames drawn, all 1,199 commands reproduced from each camera and 1,198 clean following receipts.
- Compare the JPEGs through the first different command, or to the end if the replies match. Confirm each early move against the catch, the new tile and one charge spent. Check the order of the keys, time to common floors on the first attempt and the best visible score across all attempts.
- Require at least one higher score, zero lower scores and all early steps confirmed before pursuing the remaining selection checks. Every date counts. A missed confirmation or incomplete comparison holds the candidate back.

## One win and three ties

I got **131 more points** on the December 5 practice board. The faster player sent the same first **695 keys** in order. It had time to send nine more, climb two floors and collect one more nutrient. The score is the floor number times the number of nutrients. **31 × 49 became 33 × 50**.

| Date in 2035 | Current | Earlier step | Confirmed early moves | Last shared floor on the first attempt | Time gained at that floor |
| --- | ---: | ---: | ---: | ---: | ---: |
| December 3 | 1,519 | 1,519 | 24 | 31 | 4.6 s |
| December 4 | 1,395 | 1,395 | 15 | 31 | 1.4 s |
| December 5 | 1,519 | **1,650** | 17 | 31 | 2.8 s |
| December 6 | 1,032 | 1,032 | 22 | 24 | 4.4 s |

On December 3 I reached floor 31 earlier and spent the time on that same floor. On December 6 both players arrived on floor 24 with one charge each. They ran dry and restarted. The faster player reached floor six on the second attempt, two floors farther. Both scores peaked on the first attempt.

I checked all **78** early steps. In each case the next picture showed a nutrient and the expected charge, followed by the new position and one charge spent. I saw four different starting layouts, one win and zero losses. I then checked the copy Kaggle sent back and selected the [new notebook](qualification.md). [All game results](series-results.json) · [Checks](check_series.py) · [Original plan](https://github.com/lucronn/sdcp/blob/5f75728aeff42ba519ecc77d41e0a4ef40ae0f69/benchmarks/maze-reserves/harvest-step/fresh-boards.md)

## Same picture, opposite directions

I found two games where the players asked for different keys at the same point in their move sequence. In each game the two pictures were byte for byte identical. I replayed each player's own history up to that choice, swapped only the time remaining on the last observation and stopped after reading the reply.

| Board | Decision | Current player | Earlier step | After swapping the time |
| --- | --- | --- | --- | --- |
| December 4 | Key 690 on floor 30 | Down with 3.4 s | Up with 6.4 s | Current went Up, trial went Down |
| December 6 | Key 682 on floor 2 after a restart | Right with 4.8 s | Up with 9.2 s | Current went Up, trial went Right |

Both players check whether to head for the stairs in the last five seconds. The earlier step got the trial to the same square with more time to explore. On December 4 the trial led by three seconds at that choice. It took four extra moves to the next floor and arrived 1.4 seconds ahead. Both players scored 1,395. The scores in the table above come from the original games. [Time swaps](clock-results.json) · [Replay](check_clock.py)

On December 5 the players sent the same keys in the same order through the end of the original game. Sixteen shorter waits saved 3.2 seconds by key 695. The seventeenth happened in the extra time on floor 33.

## Reproduce the comparison

I used the [originally registered schedule](https://github.com/lucronn/sdcp/blob/5f75728aeff42ba519ecc77d41e0a4ef40ae0f69/benchmarks/maze-reserves/harvest-step/fresh-boards.md). The organizer used seed 1899057164 throughout. I checked the dates and the four distinct opening wall layouts in the actual pictures. Each installation matched the registered source, notebook and agent, verified the same 102 files, and passed its installed tests. Every game drew 4,800 frames. The eight independent replays reproduced **9,592** replies and verified **9,584** following acknowledgments. The final reply in each game has no following picture.

Follow the [setup instructions](README.md). Use the installed current player as `parent/installed` and the earlier step as `trial/installed`. The replay checks the archive digests and streams the pictures in blocks. Each player runs in a separate process. From this directory run

```sh
python -B check_series.py assets kit parent/installed trial/installed > verified.json
diff -u series-results.json verified.json
python -B check_clock.py dec04 selected parent/installed kit assets > original-time.json
python -B check_clock.py dec04 trial trial/installed kit assets > earlier-time.json
python -B check_clock.py dec06 selected parent/installed kit assets > dec06-original.json
python -B check_clock.py dec06 trial trial/installed kit assets > dec06-earlier.json
```

[Eight jobs](https://github.com/lucronn/sdcp/actions/runs/52105701962) · [Installation and archive checks](series-archives.json) · [Original recordings and trial notebook](https://github.com/lucronn/sdcp/releases/tag/maze-harvest-step) · [Issue 322](https://github.com/lucronn/sdcp/issues/322)
