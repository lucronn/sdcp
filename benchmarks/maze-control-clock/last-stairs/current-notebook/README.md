# Can the maze player bank its score before time runs out?

Blarglike scores nutrients multiplied by floor. With a few seconds left, a staircase can be worth more than another flower. In an earlier Ubuntu comparison the stair player led 285–266 on the last shared picture. Both games ended short of two minutes. [Earlier game and clocks](../two-flowers/october.json)

This trial puts the same five-second rule into the selected racing notebook. The player reads the pictured walls, flowers, charge, floor and nutrients before deciding. The organizer supplies the remaining time. The new notebook keeps pursuing two flowers straight ahead when they fit the time and charge budget and outscore the stairs.

Freeze the two notebooks and run each for two minutes on the same Apple M4. October repeats the truncated board. May and November are new dates, with play order reversed on May. Keep every original. Repeat a pair once only if a participant misses a turn. Require all 599 replies per game, all 2,400 drawn frames, identical dated opening walls, identical pictures and controls before the final five seconds and a score confirmed in two consecutive pictures. Consider the trial for further release qualification only if October and a new board improve, the other new board holds, and the cross-game and Linux checks also pass. [Three dates and run order](schedule.json) · [Frozen notebook identities](builds.json) · [Source change](planner.patch)

Ubuntu x86-64 also plays each registered pair in order using the stock wall limit. A short native game retains its pictured score, clock and original recording. [Public registration](https://github.com/lucronn/sdcp/issues/181)

## The complete October board

The two players saw the same opening and made the same decisions until 115.4 seconds. The current notebook went left for one more flower. The experiment took the stairs and reached 285 at 115.8 seconds. The current notebook reached 280 at 116.2, climbed at 117.0 and scored **300**. Both games delivered 599 decisions and drew 2,400 frames. The highest scores were each visible on two successive game pictures. The experiment ran out of charge, and its last two pictures no longer displayed a score. The organizer saved 0.0 for each practice entry. [26-second replay](one-more-flower.mp4#t=0.1) · [Original score readings and clock](mac-october.json) · [Camera archive digest](mac-october-archive.json)

The stair-first experiment missed its October condition. The next player considers whether it can harvest one flower and still reach the stairs before the clock runs out. Replaying four older boards preserved the earlier January decision to take the stairs and all 599 recorded decisions on each of August, February and March. The dated native trials continue. [Second experiment and acceptance criteria](flower-then-stairs/) · [Historical decision replay](flower-then-stairs/earlier-cameras.json) · [Native Ubuntu games](https://github.com/lucronn/sdcp/actions/runs/51474762208)

## All three finished on both hosts

The Mac and Ubuntu games returned the same scores on each board. For this table, a score must appear on two successive decision pictures. The last delivered screen is listed when it changes the reading.

| Board | Current contestant | Stairs first | Last screen |
| --- | ---: | ---: | --- |
| October | 300 | 285 | Current 300. The stair player exhausted its charge and its score disappeared. |
| May | 360 | 408 | Current 384 and stair player 408. Both had 24 nutrients, on floors 16 and 17. |
| November | 416 | 442 | Current 416 and stair player 442. Both had 26 nutrients, on floors 16 and 17. |

Each of the 12 games delivered all 599 scheduled decisions and drew all 2,400 frames. On each host the two players received identical pictures and made identical moves before the five-second window. All 12 organizer outputs had an empty raw score and a saved score of 0.0. The stair player won both new boards and missed the required October improvement. The current contest entry stays selected. [Six paired measurements](completed-pairs.json) · [Original archives and hashes](archives.json) · [Native Ubuntu receipts](ubuntu-hosts.json)

## Checking the original archives on a small disk

The ten-minute January archive contains 2,375 distinct JPEGs totalling 1.11 GB. The verifier reads every original, checks its bytes against the recorded digest and reads the visible scoreboard. It writes only the full pictures needed to inspect the opening walls, the first different move and the finish. That took **22,299,690 bytes across 55 pictures**, plus the small organizer receipts. Rebuilding both earlier notebooks and rereading the archive reproduced the full comparison, including the **9,225 and 9,102** scores witnessed on successive decisions. The compressed download is a separate 509 MB. [Original January measurement](archived-january-storage.json) · [Earlier game recordings](../archives.json)

The same check reproduced the public Ubuntu November scorecard while keeping 21.6 MB of its 222.3 MB of distinct picture data on disk. A picture recorded only by one player cannot fill a gap in the other recording. [November measurement](archived-november-storage.json) · [Archive checks](test_archive_pictures.py)

A fresh Ubuntu worker rebuilt the earlier January notebooks, read all 2,375 pictures and reproduced the Mac's complete report. [Ubuntu receipt](archived-january-ubuntu.json) · [Native run](https://github.com/lucronn/sdcp/actions/runs/51480912167)

With the practice Python dependencies, native build tools and Zstandard installed, run the following from this directory. It downloads the original camera archive into the supplied cache, rebuilds both published participants and compares its result with the original scorecard.

```sh
python verify_archived_january.py /tmp/sdcp-january-camera
```
