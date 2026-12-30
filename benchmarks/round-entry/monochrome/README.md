# Skip the tap

At 3.2 seconds both players were headed for the same ledge. Revision 48 asked for one more tap. It arrived 200 ms later and sent the runner back the way it came. Revision 50 let the runner keep going. At 4.4 seconds it was standing on the ledge. [Watch the slowed comparison](../../../media/practice-demos/monochrome/skip-the-tap.mp4) · [Frame measurements](film.json)

I selected **revision 50**. It won all three new one-minute starts, scoring **529 to 312** in total (+69.6%). In the ten-minute game it scored **255 to 175** (+45.7%) with 710 taps, down from 993.

| TILTED practice | Seed | 48 at 30 s | 50 at 30 s | 48 at 60 s | 50 at 60 s | 48 at 10 min | 50 at 10 min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 1492122674 | 93 | 121 | 99 | 182 | — | — |
| Draw 1 | 561754727 | 99 | 159 | 104 | 250 | — | — |
| Draw 2 | 2952050052 | 99 | 131 | 105 | 141 | — | — |
| Draw 3 | 1667151130 | 98 | 124 | 103 | 138 | 175 | 255 |

All four starts used the same practice game and instructions. I checked the first minute of pictures for each player. All four sequences differed across seeds. These are local high scores. Kaggle calculates its leaderboard over 16 games. [Scoreboard pairs](scores.png) · [All measurements](summary.json)

## What the player saw

The old tracker looked for a brightly colored block. This runner and the platforms are both gray. On the original minute the color tracker found the runner on zero of 299 turns. Revision 48 pressed Space 122 times and reached 99. [Initial observations](https://github.com/lucronn/sdcp/issues/399#issuecomment-8227125090) · [Original run](0/episodes/tilted/parent.json)

I added a second way to find a runner. SDCP takes a 320-pixel-wide view, leaves out the score strip and looks for one small group of dark pixels. It removes the walls and measures lighter ledges across the screen. It can follow sloping edges as well as horizontal ones. [Player changes](monochrome.patch)

In the 200 ms before the tap at 2.4 seconds, the figure moved four pixels right. In the next 200 ms it moved four pixels left. It looked like it rose two pixels. The platform went down four in the same interval, so the runner actually rose six relative to it. Seeing both a turn and a rise after the tap lets SDCP start steering.

The player now checks where it will be when the next press arrives. It can take a running start at the edge of a side platform and turn back toward a higher landing in midair. It drops the motion estimate if it loses the figure or the timing breaks. [Alter the evidence](test_motion.py) · [Eight checks and a timing gap](motion.json)

## How I chose the trial

On the original seed, five development versions scored 120, 121, 142, 182 and 142. The fourth gave the runner room to get to the edge before jumping. Removing that adjustment gave the fifth result. I chose the fourth and froze both players before drawing three new seeds. [Five pilot score histories](pilots.json) · [Posted criteria](https://github.com/lucronn/sdcp/issues/399#issuecomment-8227125090) · [Pinned builds and reports](freeze.json)

I required a win on the original minute, at least two wins in the three new minutes, at least 20% more points in total across those three, and no loss at ten minutes. Draw 3 shows the same run at one and ten minutes. Each best score needed two consecutive pictures. I alternated which player went first. [Original](0/registration.json) · [First draw](1/registration.json) · [Second draw](2/registration.json) · [Third draw](3/registration.json)

Across 26 minutes, the two installed notebooks reproduced all 7,792 decisions from 31,168 pictures. The games returned 7,784 receipts, one fewer than the number of decisions in each run. All the recorded inputs were valid. In the ten-minute game, revision 50 took 12.2 ms at the median, 15.1 ms at the 95th percentile and 38.2 ms at most.

Two earlier ten-minute attempts with revision 50 missed one observation each. I kept their timing records, repeated the run and used the same low-latency macOS scheduling for both ten-minute players. Each completed all 2,999 decisions. [Timing gaps and accepted run](3/episodes/tilted/candidate.json) · [Revision 48](3/episodes/tilted/parent.json)

## What else I checked

- The installed notebook and two patch builds produced the same SHA-256, `d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9`. All 25 commands passed, including 1,112 installed tests, 230 regressions, 13 restarts and 77 road cases. [Build manifest](build.json) · [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl)
- Revision 50 matched the returned Kaggle notebook on all four sample openings, covering 596 controls and 596 decision images. The trial's slowest response in those runs was 53.211 ms. [Four samples](sample.json)
- One player across 32 recorded games matched new instances on all 9,568 requests. Revision 50 matched revision 48 in 31 games. Only TILTED diverged, at frame 64. Results on old pictures beyond that turn measure reproducibility only. [Regression results](regression.json)
- All 74 tests with one late reply matched the earlier results. The other games also matched on 297 tests with two late replies. Of the three supported TILTED pairs, two kept the new skip. Delays at frames 48 and 56 cost the observation that confirmed the turn. Fifteen later pairs fell beyond the first changed input. [Replay checks](regression.py)
- Both control descriptions reproduced the same 4,185 actions on five JUJUMP recordings. The earlier checks also covered 4,209 opening replies and 2,970 aiming replies. [Earlier openings](original.json) · [Aiming replies](prior-words.json) · [Jump pictures](geometry.json) · [Aim](aim.json) · [Flight](flight.json) · [Controls](words.json)

## Reproduce the comparison

Use the shell and the pinned practice environment from the [revision 48 rebuild](../landing/README.md#reproduce-the-comparison). Keep the revision 48 release and the licensed practice cache. Set `RETURNED` to the local path of the [returned sample archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip). The regrade reads the verified reports in this directory. New measurements go under `$OUT`.

```bash
cd "$BENCH/round-entry/monochrome"
OUTPUT="$OUT/monochrome"
R50="$OUTPUT/build/release"
BOOK50="$R50/sdcp-contest.ipynb"
PIN50=d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9
mkdir -p "$OUTPUT"
"$PY" -I -B qualify.py "$BOOK48" "$SOURCE" "$KIT" "$BENCH" "$OUT/support/installed" \
    "$OUT/support/archive" monochrome.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R50/build.json"
cmp imports.json "$R50/imports.json"
cmp "$BOOK50" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK50" "$OUTPUT/checks/normal.ipynb"

player=("$BENCH" "$KIT" "$R50" "$PIN50")
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK48" "$BOOK50" "$PIN50")
"$PY" -I -B test_motion.py "${player[@]}" > "$OUTPUT/motion.json"
"$PY" -I -B regression.py "${player[@]}" > "$OUTPUT/regression.json"
"$PY" -I -B ../landing/test_landing.py "${player[@]}" > "$OUTPUT/geometry.json"
"$PY" -I -B ../named-controls/language.py "${player[@]}" > "$OUTPUT/words.json"
"$PY" -I -B ../release-aim/test_aim.py "${player[@]}" > "$OUTPUT/aim.json"
"$PY" -I -B ../flight-time/test_flight.py "${player[@]}" > "$OUTPUT/flight.json"
"$PY" -I -B ../named-controls/equivalence.py "${player[@]}" ../flight-time/episodes --prior > "$OUTPUT/prior-words.json"
"$PY" -I -B ../landing/regression.py "${player[@]}" ../named-controls/episodes --prior > "$OUTPUT/original.json"
for file in motion regression geometry words aim flight prior-words original
do
    cmp "$file.json" "$OUTPUT/$file.json" || exit 1
done
"$PY" -I -B study.py check "${common[@]}" . --comment 8227125090
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/skip-the-tap.mp4" > "$OUTPUT/film.json"
```

### Run again from scratch

The following commands record new timings. Runtime measurements and their hashes can change. Using the same public comment number repeats the draw.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK50" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R50" "$OUTPUT/sample.json"
"$PY" -I -B study.py freeze "${common[@]}" "$OUTPUT"
"$PY" -I -B study.py register "${common[@]}" "$OUTPUT" --comment 8227125090
for index in 0 1 2 3
do
    order=(parent candidate)
    if ((index % 2))
    then
        order=(candidate parent)
    fi
    for role in "${order[@]}"
    do
        for stage in record pack
        do
            launch=()
            if [[ "$index" == 3 && "$stage" == record && "$OSTYPE" == darwin* ]]
            then
                launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
            fi
            "${launch[@]}" "$PY" -I -B study.py "$stage" "${common[@]}" "$OUTPUT" --index "$index" --role "$role" || exit 1
        done
    done
done
"$PY" -I -B study.py summary "${common[@]}" "$OUTPUT"
"$PY" -I -B study.py check "${common[@]}" "$OUTPUT"
```
