# The Right that was already in flight

At 6.20 seconds two Tetris players received the same picture. Both planned to put the left edge of the bar in column five. Three Right taps had been acknowledged, but the camera showed only two squares of travel. The first trial sent another Right. The correction waited. At 6.60 seconds the first bar was in column six and the corrected bar was in column five. [Watch all three original game cameras](../../../../../media/practice-demos/paired-block-moves/one-extra-right.mp4) · [Replay the planned columns](planned-columns.json) · [Check the input receipts and pictures](results.json)

![Both trials aimed for column five. Only the first trial overshot.](extra-column.png)

The released player landed the bar at **8.85 seconds**, the first trial at **10.20**, and the correction at **8.40**. The correction combined a sideways tap and Down during a clear approach and remembered the horizontal tap until its movement appeared. It only carried this information into a subsequent turn when the piece, pile, direction, destination and input receipt agreed. [Two-key controller](../falling_blocks.patch) · [Correction](falling_blocks.patch)

## Sixty seconds on each board

Each cell gives **rows cleared / pieces placed**. I used board A to diagnose the extra Right. I froze the revised notebook before checking C, then ran a third seed at a different window size on D. The first trial ran on A and C. [Registered criteria](registration.md)

| Board | Released player | First trial | Counts outstanding taps |
| --- | ---: | ---: | ---: |
| A | 3 / 14 | 2 / 14 | 3 / 17 |
| C | 1 / 13 | 0 / 14 | 3 / 13 |
| D | 5 / 15 | — | 5 / 16 |

Across C and D, the released player cleared **6** rows and the correction cleared **8**. The correction met the registered line and reply thresholds on these boards. All eight local Mac games ran through the original practice organizer. They answered all **2,392** decisions with zero refused, dropped or replaced inputs. An independent scorer reconstructed each landing and line clear from consecutive camera frames. The games’ own point counters also rose. On A the release and correction scored 440 and 470, on C they scored 230 and 430, and on D they scored 547 and 639.

![Original final scores and rows from each game](final-counters.png)

The same correction reproduced all 899 original decisions on a separate plain Tetris board. The notebook’s six native helpers compiled, its source suite passed 807 tests and the seven focused movement tests passed. [Source suite](source-tests.txt) · [Plain-board comparison](plain-replay.json) · [Combined-move checks](../test_pair.py) · [Outstanding-tap checks](test_credit.py)

On native Ubuntu the two live boards produced 6 versus 8 rows. These results qualify the revised notebook for ordinary contest practice. [Linux camera and stock qualification](selection/README.md)

## Replay or run the notebook

[Download the tested practice notebook](https://raw.githubusercontent.com/lucronn/sdcp/main/benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/paired-moves.ipynb). Its SHA-256 is `2b1bcb3e0549b684072edb8ac44c3e251448f546be7a41e2b272e796f18054cb`. This is a local contest-practice result.

Rebuild the [first trial](../README.md), then run `python ../rebuild.py candidate.ipynb revised.ipynb --pending` from this directory. Run `python measure.py --check` to recount the stored games and `python planned_column.py revised.ipynb revised --check` to compare the first 41 full replies and their intended landing column. The paired archives contain original camera JPEGs, receipts, notebook hashes and the organizer’s Parquet.

| Original archives | Released player | First trial | Correction |
| --- | --- | --- | --- |
| A | [Release](../a-release/game.tar.xz) | [First trial](../a-candidate/game.tar.xz) | [Correction](a-revised/game.tar.xz) |
| C | [Release](../c-release/game.tar.xz) | [First trial](../c-candidate/game.tar.xz) | [Correction](c-revised/game.tar.xz) |
| D | [Release](d-release/game.tar.xz) | — | [Correction](d-revised/game.tar.xz) |
