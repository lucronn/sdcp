# One win and one loss on two fresh maze boards

The challenger gained 851 points on April 11 and lost 1,449 on June 8. All four games ran for ten game minutes and delivered all 2,999 replies. The installed notebook stays selected. The December 21 holdout remains reserved.

| Board | Installed peak | Challenger peak | First different move | Outcome |
| --- | ---: | ---: | --- | --- |
| April 11 | 5,551 | 6,402 | 7:10, installed left and challenger down | Qualified |
| June 8 | 1,911 | 462 | 0:55, installed up and challenger left | Missed |

![Two original maze junctions with arrows for the installed and challenger moves, above their ten-minute score histories](comparison.png)

April's players saw the same picture and picked the same move on their first 2,149 turns. On floor 61 the installed player turned left and ran out of charge. The challenger turned down, reached another flower and continued to floor 66. Both peaks came on the first life. [April score, pictured openings and lives](april-11.json)

On June's first different move, taking the stairs gave the challenger 120 points on its first life against the installed player's 110. The ten-minute result went the other way. The installed player reached floor 39 with 49 food on its fifth life, scoring 1,911. The challenger peaked on its third life at floor 22 with 21 food. [June score, pictured openings and lives](june-08.json)

I replayed the installed games with the challenger and let its normal route planner keep its move whenever the stair rule tried to override it. On June this reproduced **all 2,999 installed moves**, including the 1,911-point run. The rule tried to change just two of those controls, at six and four charge on the first life. On April the same experiment still chose the challenger's productive down move. The stairs rule had accepted the planner's proposal there. [Native challenger replay and the two June controls](replay-candidate.json) · [Independent Linux replay](linux-replay.json)

June's first move picked up food before the recorder obtained two settled board readings. In both games the original full-charge, zero-score picture at frame 64 and the adjacent pictures at frames 76 and 80 showed the same first-floor walls and date. The checker verifies those JPEGs against the delivered hashes. It rejects a missing turn, restart, depletion or floor change between them. [Opening checker](../../../../../../../qualification/check.py) · [Failure cases](test_opening.py)

A follow-up changed the stair rule below eight charge. It recovered June’s installed route and changed three other target games. [Eight-game cutoff experiment](../low-charge/)

## Registered games

These comparisons test whether the maze repair holds up on layouts outside the six known games. The installed notebook is `f19c42c1`. The challenger is `0428e64d`. Each gets one ten-minute Mac practice game per board once the six known games qualify.

| Practice date | First game | Second game |
| --- | --- | --- |
| April 11, 2026 | Installed | Challenger |
| June 8, 2026 | Challenger | Installed |

The dates came from the first two words of an earlier public commit. Neither appeared in 354 Mac or 359 Linux practice receipts at registration. For the six Mac and five Linux maze runs missing a date field, two opening JPEGs per run showed January 1. Each picture matched its turn hash. [Original draw and acceptance criteria](../../remaining-qualification.md) · [Mac inventory](mac-inventory.json) · [Linux inventory](linux-inventory.json)

The two dates can run side by side. Within a date, the first game finishes before the second starts. Each game gets a fresh organizer process. The recorder keeps both pictured scores, all delivery receipts and the first different move on a shared picture. A board qualifies when the pictured dates and opening walls match, both games last ten game minutes, and the challenger scores at least as high as the installed notebook with 2,999 clean replies. Both first attempts stay in the record. December 21 is the final comparison if both fresh boards qualify. [Launcher and score checker](pairs.py)

## Replaying the games with fewer pictures

The notebooks reproduced all **11,996 live moves** on both Mac and Linux. Reading the recorded board and counters earlier cut the opening from **60 JPEG turns to 16 per game**. Across the four recordings that reduced JPEG input from **99.0 MB to 17.5 MB**. With the first board reading and its JPEG both withheld, every replay stopped at turn 17. [Input counts and control checks](replay-inputs.json) · [16-turn opening picture package](opening-required.tar.xz) · [Extra pictures for the 60-turn baseline](opening-baseline-extra.tar.xz)

| Mac replay of the first 60 moves | April, 60 JPEGs | April, 16 JPEGs | June, 60 JPEGs | June, 16 JPEGs |
| --- | ---: | ---: | ---: | ---: |
| Installed, median CPU time | 297 ms | 112 ms | 337 ms | 114 ms |
| Challenger, median CPU time | 215 ms | 70 ms | 245 ms | 72 ms |

Each row compares the same notebook on the same recorded turns. Both modes then replayed the remaining 2,939 moves from the recorded readings. [Timing samples for the installed notebook](timing-parent.json) · [Challenger samples](timing-candidate.json) · [Median CPU and wall times](opening-timing.json)

## Reproduce the comparisons

Run these commands from this directory using the organizer's Python environment. The native checks take the two frozen notebooks and an unpacked organizer directory containing `games.json` and `gga/`. Each rebuild compiles the notebook's own native helpers.

```sh
python pairs.py check april-11
python pairs.py check june-08
python replay.py native parent "$INSTALLED_NOTEBOOK" "$ORGANIZER"
python replay.py native candidate "$CHALLENGER_NOTEBOOK" "$ORGANIZER"
python replay.py audit
python timing.py measure parent "$INSTALLED_NOTEBOOK" "$ORGANIZER"
python timing.py measure candidate "$CHALLENGER_NOTEBOOK" "$ORGANIZER"
python timing.py audit
```

The first 60 replies span 12 seconds of game time. The baseline replay reads a JPEG on every one of those turns. The smaller replay uses the saved board and counters as soon as both are available, and uses the original JPEG when a reading is missing. A separate check withholds the first board reading and its picture. The timing samples start after extraction and player loading. They include the fresh navigator, reading the turn journal, decoding the required pictures and choosing all 60 replies. Each method warms up once, followed by eight pairs in alternating order. Live contest play still receives the organizer's pictures. [Replay inputs](replay.py) · [Timing code](timing.py)
