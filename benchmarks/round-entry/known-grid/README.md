# Keeping the center after a clear

Revision 68 won two one-minute FORFOUR games against revision 66, tied five and lost none. I selected 68 for the next practice comparison. Across the seven games it pressed Space 264 times, down from 628. [Selection record](outcome.json)

![Both players see three pieces at eight seconds. At 55.6 seconds the old player has one point and the new one has ten.](clear.png)

At 8 seconds the two players saw the same three pieces. Revision 66 tapped. Revision 68 waited. From there, the old player's score stayed at 1. The new player reached 5 at 27.45 seconds, 6 at 51.55 and 10 at 55.35. [Recorded scores](clear4/episodes/forfour/candidate.json) · [Original frame hashes](picture.json) · [Image source](picture.py)

## What changed

The earlier notebooks agreed on every picture and every action on the four boards I drew [last time](../guide-mark/outcome.json). I kept the three where I could see the player lose its bearings. In two games it scored, cleared pieces and then lost the center. On the third it counted a small space between four touching pieces as a separate piece.

The player already knows how to learn a quarter turn from two pictures. Revision 68 saves the distance between adjacent pieces and the color of the pivot from that turn. It can work with just one to three pieces if the center, spacing and incoming piece still agree. It can also ignore one dot halfway between four occupied squares. This only applies on a board where it has already observed a rotation. [Player changes](opening-timing.patch) · [46 checks](grid.json) · [Seven earlier turn checks](turn.json)

On the archived boards the first different decisions came at 21.8, 46.8 and 8.0 seconds, in table order. Each time 66 pressed Space for 100 ms and 68 waited. I stopped comparing recorded inputs at that point. The recordings then contain replies to actions the new player never took. All 1,495 responses on the other five games matched. [Old replies](before.json) · [New replies](after.json) · [Comparison code](trace.py)

## Seven paired games

I registered the two notebooks, checks and win conditions before drawing four new boards. The first three repeat the earlier problem boards. I alternated who played first. Each arrow reads from revision 66 to 68. The last column links to compressed archives of the observations, decisions and receipts. [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8239748474) · [Frozen files and rules](freeze.json) · [Organizer](study.py)

| Draw | Seed | At 30 s | At 60 s | Space presses | Replays |
| --- | ---: | ---: | ---: | ---: | --- |
| [One piece left](clear1/summary.json) | 3267621447 | 36 → 36 | 36 → 36 | 99 → 10 | [66](clear1/episodes/forfour/parent.tar.xz) · [68](clear1/episodes/forfour/candidate.tar.xz) |
| [Four touching rims](junction/summary.json) | 3962952385 | 0 → 0 | 0 → 0 | 43 → 18 | [66](junction/episodes/forfour/parent.tar.xz) · [68](junction/episodes/forfour/candidate.tar.xz) |
| [Three pieces left](clear4/summary.json) | 2287253256 | 1 → 5 | 1 → 10 | 135 → 21 | [66](clear4/episodes/forfour/parent.tar.xz) · [68](clear4/episodes/forfour/candidate.tar.xz) |
| [Fresh 1](fresh1/summary.json) | 4192648614 | 0 → 0 | 64 → 64 | 51 → 32 | [66](fresh1/episodes/forfour/parent.tar.xz) · [68](fresh1/episodes/forfour/candidate.tar.xz) |
| [Fresh 2](fresh2/summary.json) | 3228270947 | 36 → 36 | 36 → 36 | 106 → 23 | [66](fresh2/episodes/forfour/parent.tar.xz) · [68](fresh2/episodes/forfour/candidate.tar.xz) |
| [Fresh 3](fresh3/summary.json) | 3608188192 | 0 → 0 | 49 → 49 | 59 → 59 | [66](fresh3/episodes/forfour/parent.tar.xz) · [68](fresh3/episodes/forfour/candidate.tar.xz) |
| [Fresh 4](fresh4/summary.json) | 3010590953 | 4 → 5 | 4 → 5 | 135 → 101 | [66](fresh4/episodes/forfour/parent.tar.xz) · [68](fresh4/episodes/forfour/candidate.tar.xz) |

The 64 and 49 were ties. Both players scored those points after 30 seconds. The only win on a fresh board was 4 to 5. The earlier draw with four touching rims still scored zero.

I required at least one win on an earlier board and a fresh board, no losses and a second confirmed increase on a previously scoring board. All 4,186 decisions replayed from 16,744 pictures with 4,172 receipts, zero input errors and zero invalid attempts. [Decision code](decision.py) · [Outcome](outcome.json)

## Release checks

The two builds and the ordinary notebook packaging agreed on `3d481bc60b7346b86893efe7fe0cc6cc2a48672b37d9093b6f3c8d084257c997`. All 27 commands passed, including 1,112 installed tests, 230 regression checks and 13 restart checks. Across 32 recordings, 9,568 decisions matched fresh starts. [Build](build.json) · [Qualification](checks/qualification.json) · [Reset comparisons](retained.json)

The four official samples ran for 30 seconds each. They returned 596 replies with 592 receipts and no timeouts. The slowest reply took 44.213 ms. The public score estimate stays at 0.1625 with low confidence. It uses two earlier Kaggle scores and has no measurement of how this change performs on hidden games. [Sample checks](sample.json) · [Calibration](estimate.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the pinned Python interpreter (`PY`), benchmark checkout (`BENCH`), competition kit (`KIT`), extracted source (`SOURCE`), licensed practice cache (`CACHE`), output directory (`OUT`) and returned sample archive (`RETURNED`). Keep `R50`, `BOOK50` and `PIN50` from that build. Run the [revision 66 release checks](../opening-player/README.md#reproduce-the-comparison) through the notebook comparisons to set `R66`, `BOOK66` and `PIN66`.

Build revision 68 directly from the revision 50 notebook using the patch in this directory. The commands read the expected notebook hash from [build.json](build.json) and the numeric registration comment ID from [clear1/registration.json](clear1/registration.json). Run the blocks in one shell with a fresh `$OUT/known-grid` directory.

```bash
set -euo pipefail
cd "$BENCH/round-entry/known-grid"
OUTPUT="$OUT/known-grid"
R68="$OUTPUT/build/release"
BOOK68="$R68/sdcp-contest.ipynb"
PIN68=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["notebook"])' < build.json)
COMMENT=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["public_comment"])' < clear1/registration.json)
export COMMENT
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R68/build.json"
cmp imports.json "$R68/imports.json"
cmp "$BOOK68" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK68" "$OUTPUT/checks/normal.ipynb"
```

Compare both players on the original recordings. Each command reads the installed player. The two traces stop using a game’s observations once a reply changes.

```bash
player=("$BENCH" "$KIT" "$R68" "$PIN68")
"$PY" -I -B test_grid.py "$R68/modules" "$KIT" > "$OUTPUT/grid.json"
"$PY" -I -B ../tap-response/test_turn.py "$R68/modules" "$KIT" "$BENCH" > "$OUTPUT/turn.json"
"$PY" -I -B trace.py "$BENCH" "$KIT" "$R66" "$PIN66" > "$OUTPUT/before.json"
"$PY" -I -B trace.py "${player[@]}" > "$OUTPUT/after.json"
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
for report in grid turn before after retained
do
    cmp "$report.json" "$OUTPUT/$report.json"
done
```

Check the published freeze, timing and decisions using the recorded inputs. The reference player is revision 66 and the challenger is revision 68. The dot selects the published evidence in the current directory.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK66" "$BOOK68" "$PIN68" "$COMMENT")
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
cmp freeze.json "$OUTPUT/freeze.json"
for draw in clear1 junction clear4 fresh1 fresh2 fresh3 fresh4
do
    "$PY" -I -B study.py check "${pair[@]}" . "$draw" > "$OUTPUT/$draw.json"
done
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B decision.py decide "$BENCH" . --comment "$COMMENT" > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B picture.py "$BENCH" . "$OUTPUT/clear.png" > "$OUTPUT/picture.json"
```

The three screen crops come from the shared frame 160 and both copies of frame 1,112 on the third board. Font rendering can change the final PNG hash.

For fresh captures, copy [freeze.json](freeze.json) into an empty directory. Use its path in place of the dot in the `study.py` command. Start each draw with `register`, then use `record` and `pack` with `--role parent` or `--role candidate` in the order listed in the new registration. Finish each draw with `summary` and `check`. The same comment ID repeats the board draws. Host timing and recording hashes can vary.

To measure the four stock samples again, use the returned reference archive from the revision 50 instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK68" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R68" "$OUTPUT/sample.json"
```
