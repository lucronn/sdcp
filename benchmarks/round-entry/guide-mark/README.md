# I saved 100 key presses

Revision 66 pressed Space 121 times in a minute of FORFOUR. Revision 67 pressed it 21 times. Both scored zero. I kept revision 66. [Selection report](outcome.json) · [Registered comparison](https://github.com/lucronn/sdcp/issues/399#issuecomment-8239566227)

![At 10.4 seconds the yellow marker has a seven by five pixel opening. The first player waits and the second presses Space for 100 milliseconds.](guide.png)

## How the player lost the board

A tap turns the pieces around the gray center. The player had learned the pivot and direction by comparing pictures before and after a press. Then the yellow line crossed the next piece. The opening in its center measured seven pixels along the line and five across. The reader needed 5.44 pixels each way. After a second of stillness, the player treated the board as a finished round. It sent the last 117 presses at 400 ms intervals. [Original run](../opening-player/episodes/forfour/candidate.json) · [Replay check](before.json)

I let the reader accept a five-pixel opening across the line once it had learned a rotation. The piece still had to sit alone on the line, with the usual width and a matching rim on all four sides. This left the test for settled pieces intact. [Change to the player](opening-timing.patch) · [Guide checks](guide.json)

Both players saw the same first 212 frames. At frame 208 the new reader found eight settled pieces and the incoming yellow one. It chose a destination three turns away and sent one tap. The first different picture arrived at frame 213. A refused press, a missing receipt, a missing picture, an unavailable key tool, a held key and a busy program each produced a skip in six separate checks. [First different reply](after.json) · [Measured pixel bounds](picture.json) · [How the picture was made](picture.py)

## One minute on each board

Both players got the same starting board and controls for each draw. I alternated who played first. The score reader required the same number in consecutive pictures. All five pairs had the same scores at 30 seconds and one minute. Each recording contains the JPEGs and the decisions that followed them.

| Draw | 66 presses | 67 presses | 66 score | 67 score | Recordings |
| --- | ---: | ---: | ---: | ---: | --- |
| [Original](original/summary.json) | 121 | 21 | 0 | 0 | [66](original/episodes/forfour/parent.tar.xz) · [67](original/episodes/forfour/candidate.tar.xz) |
| [Fresh 1](fresh1/summary.json) | 99 | 99 | 36 | 36 | [66](fresh1/episodes/forfour/parent.tar.xz) · [67](fresh1/episodes/forfour/candidate.tar.xz) |
| [Fresh 2](fresh2/summary.json) | 22 | 22 | 0 | 0 | [66](fresh2/episodes/forfour/parent.tar.xz) · [67](fresh2/episodes/forfour/candidate.tar.xz) |
| [Fresh 3](fresh3/summary.json) | 43 | 43 | 0 | 0 | [66](fresh3/episodes/forfour/parent.tar.xz) · [67](fresh3/episodes/forfour/candidate.tar.xz) |
| [Fresh 4](fresh4/summary.json) | 135 | 135 | 1 | 1 | [66](fresh4/episodes/forfour/parent.tar.xz) · [67](fresh4/episodes/forfour/candidate.tar.xz) |

The original draw needed a positive score. The four new draws needed two wins and no losses. On every new draw all 299 actions and 1,196 pictures matched between players. All 2,990 requests replayed exactly across ten runs, with 2,980 receipts, 11,960 pictures and zero input errors. [Frozen criteria](freeze.json) · [Paired results](outcome.json) · [Selection code](decision.py)

I repeated seed 1977459946 and drew four new boards using unsigned CRC32 of UTF-8 `guide-mark-8239566227-fresh{n}:forfour`, with n from 1 to 4. These are new draws of a familiar game. [Draw code](study.py) · [Example draw](fresh1/registration.json)

## Other checks

The installed player passed 24 new horizontal and vertical marker checks and seven prior rotation tests. All five other games from revision 66 kept their 1,495 replies. The 32 older games retained all 9,568 replies across 31 resets. Both release builds and the normal rebuild produced the same notebook. All 27 qualification commands passed. [Tests](test_guide.py) · [Rotation checks](turn.json) · [Previous games](retained.json) · [Qualification](checks/qualification.json)

The four 30-second Kaggle samples returned 596 decisions and 592 receipts with zero timeouts. The slowest reply took 33.5 ms. The estimate stayed at 0.1625, with low confidence from two earlier scored entries. [Sample checks](sample.json) · [Estimate](estimate.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the pinned Python interpreter (`PY`), benchmark checkout (`BENCH`), competition kit (`KIT`), extracted source (`SOURCE`), licensed practice cache (`CACHE`), output directory (`OUT`) and returned sample archive (`RETURNED`). Keep `R50`, `BOOK50` and `PIN50` from that build. Run the [revision 66 release checks](../opening-player/README.md#reproduce-the-comparison) through the notebook comparisons to set `R66` and `PIN66`.

Build revision 67 directly from the revision 50 notebook using the patch in this directory. The commands read the expected notebook hash from [build.json](build.json) and the numeric registration comment ID from [original/registration.json](original/registration.json). Run the blocks in one shell with a fresh `$OUT/guide-mark` directory.

```bash
set -euo pipefail
cd "$BENCH/round-entry/guide-mark"
OUTPUT="$OUT/guide-mark"
R67="$OUTPUT/build/release"
BOOK67="$R67/sdcp-contest.ipynb"
PIN67=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["notebook"])' < build.json)
COMMENT=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["public_comment"])' < original/registration.json)
export COMMENT
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R67/build.json"
cmp imports.json "$R67/imports.json"
cmp "$BOOK67" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK67" "$OUTPUT/checks/normal.ipynb"
```

Compare both players on the original recordings. Each command reads the installed player. The two traces stop using a game’s observations once a reply changes. The guide image uses the original JPEG and the measured component box. Font rendering and PNG hashes may vary between machines.

```bash
player=("$BENCH" "$KIT" "$R67" "$PIN67")
"$PY" -I -B test_guide.py "$R67/modules" "$KIT" > "$OUTPUT/guide.json"
"$PY" -I -B ../tap-response/test_turn.py "$R67/modules" "$KIT" "$BENCH" > "$OUTPUT/turn.json"
"$PY" -I -B trace.py "$BENCH" "$KIT" "$R66" "$PIN66" > "$OUTPUT/before.json"
"$PY" -I -B trace.py "${player[@]}" > "$OUTPUT/after.json"
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B picture.py "$BENCH" "$KIT" "$R67" . "$OUTPUT/guide.png" > "$OUTPUT/picture.json"
for report in guide turn before after retained
do
    cmp "$report.json" "$OUTPUT/$report.json"
done
```

Check the published freeze, timing and decisions using the recorded inputs. The reference player is revision 66 and the challenger is revision 67. The dot selects the published evidence in the current directory.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK66" "$BOOK67" "$PIN67" "$COMMENT")
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
cmp freeze.json "$OUTPUT/freeze.json"
for draw in original fresh1 fresh2 fresh3 fresh4
do
    "$PY" -I -B study.py check "${pair[@]}" . "$draw" > "$OUTPUT/$draw.json"
done
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B decision.py decide "$BENCH" . --comment "$COMMENT" > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
```

For fresh captures, copy [freeze.json](freeze.json) into an empty directory. Use its path in place of the dot in the `study.py` command. Start each draw with `register`, then use `record` and `pack` with `--role parent` or `--role candidate` in the order listed in the new registration. Finish each draw with `summary` and `check`. The same comment ID repeats the board draws. Host timing and recording hashes can vary.

To measure the four stock samples again, use the returned reference archive from the revision 50 instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK67" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R67" "$OUTPUT/sample.json"
```
