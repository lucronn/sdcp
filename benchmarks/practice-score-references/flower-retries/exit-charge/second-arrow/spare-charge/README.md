# Eight charge and a battery nine moves away

My maze player can remember a route that picked up extra food or charge. I tested when it should use that route on a second visit. I registered both rules before playing them. [First registration](https://github.com/lucronn/sdcp/issues/85#issuecomment-7912276535) · [Second registration](https://github.com/lucronn/sdcp/issues/85#issuecomment-7912357576)

Two rooms tell the story. On December 11 the player entered floor 17 with eight charge, six moves from a battery. On September 14 it entered floor seven with eight charge, nine moves from the nearest battery. Both attempts later ran out. The second trial used its saved detour on retries only when even the shortest walk to a battery or the stairs cost more than it had on entry. [Watch the 27-second comparison](eight-charge.mp4) · [Watch the score climb in the original game](the-last-few-moves.mp4) · [See both entrances side by side](two-entrances.jpg) · [Check the original pictures and walking distances](supply-shortage/results.json)

## Ten minutes on each board

| Ten-minute game | Reference player | First trial | Second trial | Required score |
| --- | ---: | ---: | ---: | ---: |
| December 11 | 1,216 | [1,216](december.tar.xz) | [1,260](supply-shortage/december.tar.xz) | 1,260 |
| September 14 | 957 | [957](september.tar.xz) | [957](supply-shortage/september.tar.xz) | 957 |
| June 8 | 1,911 | [1,911](june.tar.xz) | [1,911](supply-shortage/june.tar.xz) | 1,911 |
| December 21 | 1,566 | [1,566](later-december.tar.xz) | [1,566](supply-shortage/later-december.tar.xz) | 1,566 |
| October 3 | 700 | [700](october-trial.tar.xz) | [700](supply-shortage/october.tar.xz) | 700 |

The first four references are from the faster two-arrow notebook. October pairs the trials with a fresh run of the previously selected notebook. Every full game answered all 2,999 scheduled turns. The pictured best scores are from the local practice game. The gateway returned an empty raw score and wrote 0.0 to its output row. [First trial and control comparisons](results.json) · [Second trial and control comparisons](supply-shortage/results.json) · [October control](october-control.tar.xz)

## Which turn mattered?

At 2:26.0 on December 11, the first trial turned left where the reference player went up. Both entered floor four at **2:33.0 with 32 charge and 7 food**. The gateway delivered the same picture to both. The first trial reached 1,216 in ten minutes. [Junction photos](junction-pictures.tar.xz) · [Control opening](december-control-opening.mp4) · [Clean first-trial repeat](left-turn-repeat.mp4)

On floor eight the two trials reached the same picture at 3:02.8. The first sent Up. The second sent Right. They entered floor nine with 22 and 20 charge respectively, both carrying 11 food. By floor eleven the second had 14 food and the first had 13. The second trial's best was **1,260** on floor 30 at **6:22.2**. It matched 2,999 consecutive pictures and replies from the older December game. [See the December high score](supply-shortage/december-peak.jpg) · [Both paths and later floor entries](supply-shortage/results.json) · [Original game photos](supply-shortage/originals.tar.xz)

I selected the second notebook. On September 14 the second trial reached floor 29 and 957 points. Its clean December repeat matched 1,949 pictures and replies through 6:29.8. The four regular games matched all 596 pictures, controls and scorecards. On the new October board the installed player scored 700 and the second trial scored 700. Both October games showed their best score at 2:46.2. Their first different reply came at 3:49.8. Their game pictures matched on 1,150 turns and their controls matched on 1,692, out of 2,999. [Selection and all thresholds](selection.json) · [Notebook and portable source](https://github.com/lucronn/sdcp/releases/tag/maze-entry-shortage)

## Game recordings

| Game and player | Recording |
| --- | --- |
| December 11, reference at the first junction | [First 2:33](december-control-opening.mp4) |
| December 11, first trial | [Full ten minutes](full-december-left-turn.mp4) |
| December 11, first trial rebuilt | [First 3:09](left-turn-repeat.mp4) |
| December 11, second trial | [Full ten minutes](supply-shortage/full-december-supply-rule.mp4) |
| December 11, second trial rebuilt | [First 6:30](supply-shortage/supply-rule-repeat.mp4) |
| September 14, second trial | [Full ten minutes](supply-shortage/full-september-supply-rule.mp4) |
| December 11, excluded first repeat | [All 943 delivered pictures](repeat-with-one-missed-picture.mp4) |
| 2026-12-11, wall limit | [9:40.6 of game time](unfinished-cameras/december-wall-limit.mp4) |
| 2026-12-11, incomplete observation grid | [6:30.0 of game time](unfinished-cameras/shortage-repeat-missed-turn.mp4) |
| 2026-09-14, incomplete observation grid | [10:00.0 of game time](unfinished-cameras/shortage-september-missed-turn.mp4) |

## Reproduce

Download the [crossing source archive](https://github.com/lucronn/sdcp/releases/download/maze-crossing-routes/practice-source.tar.gz). From this directory in the public checkout, use Python 3.11 or later, Pillow, NumPy, Polars and FFmpeg. The two build commands take empty output directories.

```sh
python prepare.py /path/to/practice-source.tar.gz /tmp/left-source /tmp/left.ipynb
python prepare.py --shortage /path/to/practice-source.tar.gz /tmp/shortage-source /tmp/shortage.ipynb
python outcomes.py --source /tmp/left-source
python supply-shortage/shortage_outcomes.py --source /tmp/shortage-source
python selection.py
python incomplete.py
python route_delays.py
python video.py
```

The first build passed 485 tests and the second passed 484, each with six compiled helpers. The [first patch](player.patch) checks the cost of a particular turn. The [second patch](supply-shortage/player.patch) compares the pictured entry charge with the nearest stationary supply after a real depletion. The two trials start from the same research notebook. Each game's archive includes its own gateway receipt. Files byte-identical to the reference archive are restored by SHA-256.

Several concurrent games missed their decision deadlines. Two early ten-minute attempts stopped at 580.6 and 583.0 game seconds under the gateway wall clock. I retained the [original observation logs](incomplete-turns.tar.xz) and repeated the comparisons in smaller groups. The first built-notebook repeat received 943 of 944 scheduled pictures. Frame 144 was missing. Its recording is in the table, and its score is excluded from qualification. [Count the gaps](incomplete.json) · [Gateway timing for the missed turn](incomplete-repeat-grid.json) · [Shortened recordings](unfinished-recordings.json)

One December repeat missed 15 pictures. It still made the same 1,035 moves up to the identical 1,260-point picture, which arrived 2.4 game seconds later. At the first missed picture the reply to the same right turn took 157 ms round trip. In the clean run it took 8 ms. On September 14, 0 of the 16 missing pictures fell before or at the best score. [Compare each missing picture, reply and peak](route-delays.json) · [Reproduce the comparison](route_delays.py)

To replay the source decisions on the archived boards, supply the organizer's public SDK directory as the third argument to [replay.py](replay.py) or [replay_shortage.py](supply-shortage/replay_shortage.py), after the matching notebook and source directory. [First replay results](archive.json) · [Second replay results](supply-shortage/archive.json)
