# My Snake survived all three games and failed the tryout

At 7:15 on the tall board, watch the square outlined in gold. The tail moves out. Six tenths of a second later the head moves in. Eleven seconds after that, the old player on the left runs into itself. It had reached 126 squares and was at 125 just before the reset. The new one finished at 195. [Watch the 39-second comparison](../../media/practice-demos/tail-route/route.mp4)

| Ten-minute game | Food, previous → trial | Peak length | Resets | Food required | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Tall | 159 → 159 | 126 → 195 | 1 → 0 | 159 | Pass |
| Wide | 172 → 156 | 106 → 181 | 1 → 0 | 164 | Miss |
| New seed | 156 → 169 | 140 → 204 | 1 → 0 | 149 | Pass |

The wide game decided it. At five minutes the new player led 88 to 85. In the second half the old player picked up 87 more items and the new one picked up 68. Surviving all ten minutes cost too much speed on that run. The rule required at least 95% of the old tally on each of the two secondary courses. The trial came up eight short on the wide board.

I kept the previous practice build. I stopped before a private upload or a leaderboard attempt. [Measured results](comparison.json) · [Selection](selection.json) · [Issue 382](https://github.com/lucronn/sdcp/issues/382)

## The two rejected recordings

On the first wide and new-seed attempts, replies took 255–289 ms at two points near the end. Both recordings missed the decisions at frames 11,464 and 11,496. The judge rejected the incomplete data. I kept those runs and repeated just the two affected games, staggering their starts. Each repeated all 2,865 moves and 11,460 pictures through the last decision before the gap. The controls, challenger, dates, seeds, clocks and thresholds stayed fixed. The table uses the first complete recordings. [Rejected runs and timing receipts](incomplete.json)

## What changed

A body on a Snake board is also a record of where the head has been. My player saves each new head square until the sequence accounts for the whole visible body. It checks how long previous turns took to land and includes the move already underway.

At each fork it looks for a short route to food and checks whether it can get out after the extra segment grows. A square opens one move after the tail leaves it. If the pictures or acknowledgments leave a gap, it drops that history and uses the earlier steering rules while it rebuilds. It commits one turn at a time. [Source patch](route.patch) · [History and timing checks](test_routes.py)

This search rules out revisiting a square along the same route. That saves time and can miss a useful loop. It models a one-segment meal and checks the next picture for the actual change. It has no guarantee that an exit now stays open indefinitely.

## What I measured

I used two familiar layouts and a new seed on the same Snake game. The first two control games had started when I locked the thresholds, notebooks, scorer and third seed. Every challenger game started after that. I counted a pickup when the moving head reached the pictured food, the body grew and food appeared elsewhere within 12 frames. A drop from four or more squares to one counts as a reset. [Protocol](protocol.md) · [Judge](compare.py) · [Player identities](build.json)

Each ten-minute game rendered 12,000 frames. The organizer sent four pictures per decision, with the last decision at 599.8 seconds. Across six games I checked 17,994 decisions, 71,976 camera frames and 17,988 receipts. There were zero input timeouts. The [local replay](local-replay.json) reproduced all 8,997 challenger decisions.

The two builds first disagreed in the tall game at five seconds. The old player kept going straight. The challenger pressed Up. Both still took the next step to the right. The first different decision picture arrived at 5.4 seconds. That is why I included the action receipts in the replay.

- An independent check of 4,096 body shapes matched all 18,204 path searches. It checked 27,725 moves onto previously occupied squares. The planner alone took at most 0.154 ms on 95% of those turns. The older fallback also matched on 4,096 positions. [Paths](paths.json) · [Independent check](check_paths.py) · [Fallback](positions.json)
- All 20 focused tests and 1,112 installed tests passed. One historical camera-only test expected a different return value on both builds. I used the current installed check that requires the player to withhold movement when the keys control the camera. [Current check](test_trail_legend.py) · [Installed suite](tests.json)
- On four organizer starters the pictures and actions matched at all 596 decisions. The earlier aiming test still yielded 1,003 hits in 1,008 windows and 2,016 correct waits. [Starter games](stock-comparison.json) · [Aiming](targets.json)
- The old Snake recording expected a different turn at frame 100. For the wording test I used this player's actual first 40 decisions on the tall board and kept the original recordings for the other seven games. It matched 36 of 48 reworded objectives, including the same four of six Snake variants as before. The separate controls test matched 44 of 48. [Objectives](objectives.json) · [Controls](controls.json) · [Replay method](wording.py)
- The upload measured 940,516 bytes, with 108,060 bytes to spare. [Serialized request](serialization.json)

Snake practice footage comes from [Straker's game](https://gist.github.com/straker/ff00b4b49669ad3dec890306d348adc4). The [video receipt](film.json) identifies the original JPEGs behind each pause.

## Reproduction

Use Python 3.12 with the contest dependencies, FFmpeg and the organizer's GGA 1.3 kit. Run from this directory. Set KIT to the kit, SOURCE to the installed practice tree with notebook_imports.py and practice_notebook.py, PARENT to the [previous build](../hazard-colors/README.md) containing the notebook and modules, and out to an empty folder. Use absolute paths.

```sh
python -I -B ../growing-trail/prepare.py "$KIT" "$out/kit" --alternate-controls
parent="$PARENT/sdcp-contest.ipynb"
python -I -B build.py "$parent" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B freeze.py .. "$out/kit" "$SOURCE" "$parent" "$book" "$out/freeze.json" --salt tail-e3df2c867f6757e5
cmp freeze.json "$out/freeze.json"
python -I -B test_routes.py "$out/trial" .. "$KIT"
python -I -B check_paths.py "$out/trial" "$out/paths.json"
python -I -B ../trail-escape/positions.py "$out/trial/modules" "$out/positions.json" --seed 8392220670829597002
```

The [camera archive](cameras.tar.xz) contains the original JPEGs and six evidence files per game. I kept only the notebook hash from each listener record. Restore the verified modules from the two builds before running the judge.

```sh
tar -xf cameras.tar.xz -C "$out"
for course in tall wide fresh
do
    cp "$PARENT"/modules/*.py "$out/$course/parent/notebook/"
    cp "$out"/trial/modules/*.py "$out/$course/trial/notebook/"
done
python -I -B compare.py "$out" .. "$out/kit" "$parent" "$book" "$out/comparison.json"
cmp comparison.json "$out/comparison.json"
python -I -B replay.py "$out" .. "$out/kit" "$out/local-replay.json" --local
python -I -B wording.py .. "$KIT" "$book" "$out/tall/trial" "$out/objectives.json"
python -I -B film.py "$out" .. ../../site/fonts "$out/route.mp4"
```

For new browser runs, use a separate output folder with the same kit, frozen plan and notebook pair. Run the [recorder](../unfamiliar-paddle/play.py) once per player per course with the dates, field names and salts from the [registration](freeze.json). Its first argument is the installed practice tree. Use a 900-second cap for each ten-minute game. The judge writes the comparison before returning exit status 1 for a missed threshold.

```sh
GGA_PER_GAME_CAP_S=900 python -I -B ../unfamiliar-paddle/play.py "$SOURCE" "$out/kit" "$book" "$out/tall/trial" field_b --day 2026-12-21 --seed-salt gga-v1 --minutes 10
```
