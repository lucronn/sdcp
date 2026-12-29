# Reading the sign and playing the next move

The revised SDCP player went from zero to four scoring games on the six rematches. I froze it again and tried six new games. It took no action in any of them. My ranked #389 notebook scored in two.

[Development rematches](../../../media/practice-demos/round-entry/rematch.mp4) · [Independent games](../../../media/practice-demos/round-entry/new.mp4) · [Original trial](../README.md) · [Player freeze](https://github.com/lucronn/sdcp/issues/398#issuecomment-8180569964) · [New game registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8180619806)

## What changed

I stopped the label reader from treating a solid block of color as letters. It now looks for a filled play symbol at a wider range of sizes. The start reader can use a pictured key or explicit play symbol even if it still needs to work out the following move. It keeps the launch receipt, release and screen change checks. An early version clicked on a generic start icon despite a conflicting restriction. I kept the original failure and narrowed the rule before freezing the revision.

For dragging, the instructions and the objective can each name the same source and destination. Both objects have to agree. For capture moves, the reader checks the spacing of all eight rows and columns when a border extends past the playing surface. [Patch](recovery.patch) · [Language tests](test_language.py) · [Screen tests](test_prompt.py) · [Input tests](test_handoff.py) · [Board tests](test_grid.py)

## Six development rematches

These are the games I used to fix the previous player. I replayed the original #389 and #397 cameras and gave the revision one 30-second run in each game with the same files, seeds and scoring rules. The revised player started all six and beat each earlier build on four. The original #398 player had started one and scored zero. I checked all 894 revised decisions against the recording.

| Game | Start | First point | Final result |
| --- | ---: | ---: | --- |
| Pier Dash | 0.40 s | — | No jumps |
| Drop Station | 0.45 s | 1.90 s | 8 drops |
| Beacon Drift | 0.45 s | 0.85 s | 8 hits |
| Kiln Four | 0.45 s | — | No discs |
| Ink & Ivory | 0.40 s | 0.90 s | 8 capture moves |
| Slate Hollow | 0.40 s | 1.10 s | 1 safe reveal |

The registered score stops at eight. The games continued counting. The final photographs at 29.8 seconds show 20 drops, 73 hits and a 61–3 win playing black. The earlier players scored zero in every row. [Drops](rematch/drag-596.jpg) · [Hits](rematch/aim-596.jpg) · [Final board](rematch/discs-596.jpg) [Rematch manifest](rematch/registration.json) · [Results](rematch/results.json) · [Decisions](rematch/trial-replay.json)

## Opening instructions

The revision got all 24 supported examples right on the set used for development. Three other agents then wrote new instructions without seeing the player, earlier prompts or the games behind the opening pictures. The same reader got **11 of 24** supported starts right. It waited on all 24 adverse examples. Both previous builds made one unsupported attempt on the first runner prompt. The target was 18 correct starts with zero unsupported attempts.

| Supported first replies | #389 | #397 | Revised |
| --- | ---: | ---: | ---: |
| Runner | 1 | 1 | 1 |
| Drag | 0 | 0 | 3 |
| Aim | 0 | 0 | 0 |
| Columns | 1 | 1 | 2 |
| Disc capture | 1 | 1 | 2 |
| Minefield | 1 | 1 | 3 |
| Total | 4 | 4 | 11 |

[New instructions](prompts/) · [#389](ranked-openings.json) · [#397](reference-openings.json) · [Revised](trial-openings.json) · [Development set](previous-openings.json)

## Six independent games

The same three agents wrote six games after the freeze. A separate control had to start and visibly earn a point in each before registration. All three notebooks played one 30-second round per game. The order rotated through all six permutations. Every game used a fresh reset and a fixed seed. The reader got four pictures per turn at 20 Hz. I measured settled moves and completed actions up to eight points, with zero credit for launching, passive movement or an opponent’s turn.

Each cell gives seconds to enter / seconds to the first point / final score. A dash means the player earned no point. Idle means it skipped all 149 turns.

| Game | #389 | #397 | Revised |
| --- | --- | --- | --- |
| Last Car West | 0.45 / 9.15 / 2 | 0.45 / 9.15 / 2 | Idle |
| Stamp Route | Idle | Idle | Idle |
| Tide Marks | Idle | Idle | Idle |
| Four Afloat | Idle | Idle | Idle |
| Tidepool | 0.40 / — / 0 | 0.40 / — / 0 | Idle |
| Shale Survey | 0.40 / 1.10 / 1 | 0.40 / 1.10 / 1 | Idle |

The revision lost two games and tied four against #397. It also lost two and tied four against #389. All three players were idle on Stamp Route, Tide Marks and Four Afloat. Both earlier builds started Tidepool without making a move. The revision skipped all 894 decisions, missing the targets of scoring in three games, beating #397 in two and losing none.

I replayed 2,682 decisions from 18 rounds and checked 10,728 pictures and 2,664 subsequent action receipts. The longest response took 49.967 ms. Every pair of players saw identical pictures up to the first different decision.

![First camera picture in Last Car West with the prompt Press SPACE to start](key-frame.jpg)

Here the label reader found SPACE. It also guessed that “Press” was the Enter key. The error for that guess was 0.351, just inside the 0.36 threshold. It treated the instructions as ambiguous. The same false match happened on Stamp Route and Tidepool. In Shale Survey the Enter label was wider than the word detector allowed. On Four Afloat and Tide Marks, the reader rejected the wording before it checked the picture. [Reading the sign](key-matches.json)

[Controls](fresh/controls.json) · [Scores](fresh/results.json) · [#389 decisions](fresh/ranked-replay.json) · [#397 decisions](fresh/reference-replay.json) · [Revised decisions](fresh/trial-replay.json) · [Thresholds](summary.json)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for #397. Run from this folder. The builder reproduces the first #398 notebook and applies the follow-up patch. The existing notebook writer stores the disc reader in its lossless packed format. Three builds produced the same notebook. The offline serialization measured 1,040,740 bytes.

I ran 1,112 installed tests, 230 earlier regressions, 77 road checks and 66 launch, control and board checks. I reproduced all 6,109 decisions from 41 recordings, 447 puzzle actions and the 596 starter actions and pictures. The player kept all 78 earlier complete matches across the original 96 openings. [Build](build.json) · [Tests](tests.json) · [Older recordings](history.json) · [Starter comparison](stock-comparison.json)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
for test in grid handoff prompt language
do
    python -I -B "test_$test.py" "$out/current/modules" "$KIT" "$out/$test-tests.json"
    cmp "$test-tests.json" "$out/$test-tests.json"
done
for role in ranked reference trial
do
    case "$role" in
        ranked) path="$RANKED" ;;
        reference) path="$PARENT" ;;
        trial) path="$book" ;;
    esac
    python -I -B ../openings.py ../.. "$KIT" "$path" prompts "$out/$role-openings.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
```

The rematch uses the original controls and both earlier recordings. The independent series uses 18 new recordings. Rebuild the scoring checks, restore each archive, verify every decision and render the videos with the following commands. Native compilation and encoding can give different hashes on other systems.

```sh
for series in rematch new
do
    lab="$out/$series"
    if [ "$series" = rematch ]
    then
        pin=00b4410af3382b6c551c74d53e73715b860166cd48ea61bb9c032d2f9ff6ded8
        folder=rematch
        roles=trial
    else
        pin=e9bdddb0fe939a13d88c3ff4a252eb676285bb17f533077b2241e7d8d0c20229
        folder=fresh
        roles="ranked reference trial"
    fi
    python -I -B prepare.py "$series" ../.. build.json "$lab"
    python -I -B "$lab/archive.py" unpack "$folder/cameras" "$lab"
    cp "$folder/registration.json" "$lab/"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/controls.json" --controls
    python -I -B "$lab/test_circuit.py" "$lab" ../.. "$KIT"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/results.json" --registration "$pin"
    cmp "$folder/results.json" "$lab/results.json"
    if [ "$series" = new ]
    then
        python -I -B ../key_matches.py "$lab" "$out/current/modules" "$KIT" "$out/key-frame.jpg" > "$out/key-matches.json"
        cmp key-matches.json "$out/key-matches.json"
        cmp key-frame.jpg "$out/key-frame.jpg"
    fi
    for role in $roles
    do
        case "$role" in
            ranked) path="$RANKED" ;;
            reference) path="$PARENT" ;;
            trial) path="$book" ;;
        esac
        python -I -B "$lab/replay.py" "$lab" ../.. "$KIT" "$path" "$lab/$role-replay.json" --registration "$pin"
    done
    python -I -B film.py "$lab" ../.. "$KIT" "$out/$series.mp4" --registration "$pin" --series "$series" > "$out/$series.json"
    cmp "../../../media/practice-demos/round-entry/$series.mp4" "$out/$series.mp4"
done
```
