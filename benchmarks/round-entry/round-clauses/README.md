# I broke it with “one more”

Revision 51 scored **71 out of 72** on instructions from the development set. Revision 50 scored **52**. So I gave them both new instructions. They missed the same eight lines.

I kept **revision 50** as the local candidate. [Posted rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8229025498) · [Selection checks](outcome.json) · [Player change](round-clauses.patch)

![Two frames from PARKING at 54.95 seconds with the direct and unfamiliar wording.](comparison.png)

The first sentence on the right tells SDCP exactly how to start. The next two ask it to do the same thing after losing. It couldn't work out what “one more” referred to, so it skipped every turn.

## How well did the wording travel?

I used a real opening request and checked the first action, key, timing plan and choice of when to retry. I tested each instruction with three different gameplay legends in both labelled and written form. A line counts once when all six answers match the reference.

| Instructions | Revision 50 | Revision 51 |
| --- | ---: | ---: |
| Earlier, play and retry | 42 / 56 | 55 / 56 |
| Earlier, first start only | 10 / 16 | 16 / 16 |
| New, mixed positive lines | 15 / 18 | 15 / 18 |
| New, separate gameplay directions | 7 / 12 | 7 / 12 |
| New, should stay idle | 18 / 18 | 18 / 18 |

Two agents independently wrote the new [mixed set](deck.json) and [gameplay directions](heads.json) without reading the player or the earlier tests. I recorded the hashes, qualified the notebook and [froze the comparison](freeze.json) before opening the files. Neither player enabled retries on a first-only line. The trial needed 15 of 18, 9 of 12, a combined gain and zero false starts or retries. [Earlier tests](checks/qualification.json) · [Revision 50](blind-parent.json) · [Revision 51](blind-candidate.json)

## One minute per player

I assigned the first six gameplay directions to six familiar practice games in a fixed order. Both notebooks received the same wording, game seed and gameplay legend within each pair. Revision 50 went first in the odd pairs. Revision 51 went first in the even pairs. The target was at least two wins and zero losses at one minute. [Registration](registration.json) · [All game measurements](summary.json)

| Game | Revision 50 | Revision 51 | Earlier game with direct wording |
| --- | ---: | ---: | ---: |
| [DIVARR](episodes/divarr/candidate.json) | 244 | 244 | 244 |
| [TWHOLS](episodes/twhols/candidate.json) | 11 | 11 | 11 |
| [PARKING](episodes/parking/candidate.json) | 0 | 0 | 30 |
| [ROLLS](episodes/rolls/candidate.json) | 0 | 0 | 12 |
| [RWHEEL](episodes/rwheel/candidate.json) | 105 | 105 | 105 |
| [NOTTURN](episodes/notturn/candidate.json) | 0 | 0 | 3 |

Both players made exactly the same 299 decisions in each of the six games. They stayed on the title screen throughout PARKING, ROLLS and NOTTURN. All twelve runs passed on the first attempt. The installed notebooks reproduced 3,588 replies from 14,352 pictures. The games returned 3,576 action receipts. The final turn in each recording has no next observation.

## What made the difference?

I restored the [earlier games](../restart-phrases/transfer/summary.json) and verified their images, inputs, scores and receipts. With “Press Space to start or retry after game over,” revision 51 matched all 1,794 decisions. The last column contains those archived scores. With the new instructions, it matched every move in three recordings and skipped the first tap in the other three. I stopped each replay at the first different input. [Replay evidence](baseline.json) · [Two images at the same time](figure.py)

I also tried the opening clause by itself on those three earlier recordings. In PARKING, “One tap of Space starts the game” recovered the first tap. In ROLLS and NOTTURN the shorter opening still failed. Using “Tap Space to start” got all three moving. By 0.6 seconds all three had already picked a different action from the player that understood both start and retry. In PARKING, the first-only player requested a 400 ms hold where the recorded player tapped for 100 ms. These follow-up replays helped diagnose the misses and played no part in selection.

## Checks before the draw

I made both entry paths use the same rules for recognizing a gesture and what it starts. An earlier attempt also changed two actions in cases involving a scorecard and a double tap. I tightened the check for a conflicting action. The frozen build preserved the earlier adverse decisions.

- All 27 commands passed, including 1,112 installed tests, 230 regressions, 13 restart checks and 77 road cases. Two builds from the patch and a rebuild from the installed modules produced `f07c255ed8387d28a5d586a2d7577fb8e708481c4cce63d2a675cc96ca8b699d`. [Command reports](checks/commands.jsonl) · [Manifest](build.json)
- Across 32 recorded histories, each player matched a fresh instance for all 9,568 replies. Both players gave the same replies throughout. [Revision 50](parent-history.json) · [Revision 51](history.json) · [Tracking](motion.json) · [Landings](landing.json)
- On the four Kaggle sample openings the candidate matched the returned scored notebook on 596 decisions and 596 pictures. Its slowest reply took 27.119 ms. These are local practice results. [Four samples](sample.json)

## Rebuild the player

Continue in the Bash environment from the [revision 50 rebuild](../monochrome/README.md#reproduce-the-comparison). Use the pinned offline competition kit and the local practice cache. Set `RETURNED` to the path of the [returned Kaggle sample archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip). The new build goes in an empty output directory.

```bash
cd "$BENCH/round-entry/round-clauses"
OUTPUT="$OUT/round-clauses"
R51="$OUTPUT/build/release"
BOOK51="$R51/sdcp-contest.ipynb"
PIN51=f07c255ed8387d28a5d586a2d7577fb8e708481c4cce63d2a675cc96ca8b699d
mkdir -p "$OUTPUT"
"$PY" -I -B qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" "$OUT/support/installed" \
    "$OUT/support/archive" round-clauses.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R51/build.json"
cmp imports.json "$R51/imports.json"
cmp "$BOOK51" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK51" "$OUTPUT/checks/normal.ipynb"
parent=("$BENCH" "$KIT" "$R50" "$PIN50")
trial=("$BENCH" "$KIT" "$R51" "$PIN51")
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK51" "$PIN51")
"$PY" -I -B history.py "${parent[@]}" > "$OUTPUT/parent-history.json"
"$PY" -I -B history.py "${trial[@]}" > "$OUTPUT/history.json"
"$PY" -I -B ../monochrome/test_motion.py "${trial[@]}" > "$OUTPUT/motion.json"
"$PY" -I -B ../landing/test_landing.py "${trial[@]}" > "$OUTPUT/landing.json"
"$PY" -I -B blind.py "${parent[@]}" . > "$OUTPUT/blind-parent.json"
"$PY" -I -B blind.py "${trial[@]}" . > "$OUTPUT/blind-candidate.json"
for file in parent-history history motion landing blind-parent blind-candidate
do
    cmp "$file.json" "$OUTPUT/$file.json" || exit 1
done
```

## Verify the published runs

The first command restores the twelve archives, checks the score images and repeats the decisions with the installed notebooks. The second checks the recorded qualification, the build hashes and the selection rule.

```bash
"$PY" -I -B study.py check "${common[@]}" .
"$PY" -I -B decision.py check "$BOOK50" "$BOOK51" .
"$PY" -I -B baseline.py "$BENCH" "$KIT" "$CACHE" "$R51" . \
    08a2c1c299c4107acfb8f8303276404847651f9c2a963e06cc0853fa425c29b4 > "$OUTPUT/baseline.json"
cmp baseline.json "$OUTPUT/baseline.json"
"$PY" -I -B figure.py "$BENCH" . "$OUTPUT/comparison.png"
```

## Run a new comparison

These commands measure new clocks. A new run produces its own hashes. I used the same low-latency scheduling for each player on macOS.

```bash
launch=()
if [[ "$OSTYPE" == darwin* ]]
then
    launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
fi
"${launch[@]}" "$PY" -B "$SOURCE/practice_notebook.py" "$BOOK51" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R51" "$OUTPUT/sample.json"
"$PY" -I -B decision.py freeze "$BOOK50" "$BOOK51" "$OUTPUT"
cp heads.json deck.json "$OUTPUT/"
"$PY" -I -B study.py register "${common[@]}" "$OUTPUT"
order=(parent candidate)
for game in divarr twhols parking rolls rwheel notturn
do
    for role in "${order[@]}"
    do
        arm=("${common[@]}" "$OUTPUT" --game "$game" --role "$role")
        "${launch[@]}" "$PY" -I -B study.py record "${arm[@]}" || exit 1
        "$PY" -I -B study.py pack "${arm[@]}" || exit 1
    done
    order=("${order[1]}" "${order[0]}")
done
"$PY" -I -B study.py summary "${common[@]}" "$OUTPUT"
"$PY" -I -B study.py check "${common[@]}" "$OUTPUT"
"$PY" -I -B decision.py decide "$BOOK50" "$BOOK51" "$OUTPUT"
"$PY" -I -B decision.py check "$BOOK50" "$BOOK51" "$OUTPUT"
```
