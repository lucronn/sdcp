# Turn in midair

Pressing Space makes the block jump. It also makes it turn around. Revision 47 had a habit of turning around just before it landed. [Watch the 39-second comparison](../../../media/practice-demos/landing/turn-in-midair.mp4)

Revision 48 is my new local candidate. It scored **1,775** in ten minutes of JUJUMP, up from **441**. Its first life set the high score at 88.6 seconds. You can see both scoreboards at the end of the video.

| Ten minutes of play | Revision 47 | Revision 48 |
| --- | ---: | ---: |
| Best score | 441 | 1,775 |
| Longest life | 25.3 s | 88.1 s |
| Median completed life | 14.7 s | 28.4 s |
| Landings inferred from the video | 57 | 121 |
| Game overs | 35 | 15 |
| Space presses | 643 | 746 |

I counted a landing when a block came to rest horizontally on a visible ledge. I counted only the first new contact after a tap. [Earlier run](before.json) · [New run](after.json) · [Frame analysis](flight.py)

## What a late reply costs

I added a delay to a single reply at 2.2 seconds. Both players got the same delay. Revision 48 won all five comparisons, but even a quarter of a second cut its one-minute score by more than half.

| Added delay | Revision 47 at 60 s | Revision 48 at 60 s | First different request | First different picture |
| --- | ---: | ---: | ---: | ---: |
| None | 439 | 1,234 | Frame 56 | Frame 62 |
| 250 ms | 203 | 462 | 80 | 86 |
| 450 ms | 203 | 503 | 92 | 98 |
| 650 ms | 203 | 503 | 96 | 102 |
| 850 ms | 203 | 503 | 116 | 122 |

The first row uses the opening minute of the ten-minute pair. I replayed revision 47’s [original recording](../named-controls/episodes/jujump/candidate.tar.xz) and ran revision 48 live. The other four rows come from eight new one-minute runs. I used the same game and seed 847875780 throughout. I had already used this game for development, with one-minute scores of 1,234, 520 and 1,234. These are local practice points. Kaggle scores 16 games on each leaderboard, including games the player has never seen.

I froze the notebooks before the comparison. Revision 48 needed 552 points in ten minutes, at least three short wins, at most one short loss, clean inputs and exact replay. A score had to appear in two consecutive frames. All 8,370 replies matched on replay, with 8,360 receipts across ten recordings. The last reply in each recording has no following observation. All ten recordings passed on the first attempt. [Test rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8224910665) · [Scores and matching frame hashes](episodes/summary.json) · [Recordings](episodes/) · [Recorder](capture.py) · [Verification](live.py)

![Two unscaled scoreboard crops for each player in all six comparisons](scores.png)

On all five revision 48 paths, switching the instructions between a written key and a button label produced the same 4,185 decisions. [Control comparison](equivalence.json) · [Replay code](regression.py)

## Why timing mattered

I started with the [previous ten-minute recording](../named-controls/episodes/jujump/candidate.json). Every one of the 446 taps where I could follow horizontal motion before and after the press reversed direction. The old player could spend an entire jump going back and forth between two ledges.

I tracked the block relative to moving platforms to remove camera scroll. In a 320-pixel-wide view, the median height gained over 12 frames after the first three taps was 57, 37.5 and 22.5 pixels. By the sixth tap it was zero. Finding support replenished the jump. [Measurements from revision 47](before.json) · [How I measured movement and landings](flight.py)

Revision 48 looks for a compact colored object and wide, flat supports. It requires an upward change and a reversal after an accepted jump before it starts steering. It measures horizontal speed and uses a vertical motion model fitted to the practice footage. It projects where the block and the next ledge would meet if it tapped now or waited in 200 ms increments. It favors higher, earlier contact. A gap in the camera history clears the motion estimate. [Player patch](landing.patch)

### Is the player looking at the ledge?

On frame 56 the block was moving right. I moved just the upper ledge in the four pictures that made up that observation. The player had already issued the same commands for the first 13 turns in every test. It still tapped when I moved the ledge 103 pixels right. At 166 pixels it waited. Changing the colors or recompressing the JPEGs kept the tap. A second block, missing picture, refused reply and unrelated key instruction all yielded a skip. These are edited-image checks on one decision. [All ten cases](geometry.json) · [Test code](test_landing.py)

In the actual game, revision 48 asked for that tap at 2.80 seconds. The key went down at 3.00, the first different picture arrived at 3.10, and the block landed at 3.25. Revision 47 caught the edge at 3.55. Between 16.2 and 24 seconds revision 48 found four platforms. Revision 47 missed all of them. [Camera frames and key receipts](film.json) · [Replay generator](film.py)

## Earlier games

The previous five practice games matched all 4,195 replies. For the old JUJUMP recording I stopped the action comparison at the first difference on frame 56. Continuing past that point would mean asking the new player about a path it never took. [Prior comparison](original.json)

One continuous player matched fresh instances over 9,568 decisions across 32 earlier games. The 315 reachable pairs of late replies and 74 single delays retained their previous results. Aiming and flight checks also matched, including 2,970 replies on the earlier release cameras. All four 30-second Kaggle samples matched the reference on 596 actions and 596 decision pictures. [Reset and delay checks](parity.json) · [Control wording](words.json) · [Aiming](aim.json) · [Shot timing](flight.json) · [Release recordings](prior-words.json) · [Kaggle samples](sample.json)

Two patch builds and the installed builder produced revision 48 with notebook SHA-256 `5f1c12431ecd544fe12ce31d12a5beebc9ecdc523bbaded60cc7fe49d7dbc8e3`. All 25 qualification commands passed, covering 1,112 installed tests, 230 regression cases, 13 restart checks and 77 road checks. [Manifest](build.json) · [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl)

## Reproduce the comparison

Continue in the Bash environment from the [revision 47 rebuild](../named-controls/README.md#reproduce-the-comparison). The previous benchmark provides the original ten-minute camera and the pinned organizer. The recorder requires the licensed practice cache. Use a fresh output directory. The notebook uses the existing offline packages.

```bash
cd "$BENCH/round-entry/landing"
OUTPUT="$OUT/landing"
R48="$OUTPUT/build/release"
BOOK48="$R48/sdcp-contest.ipynb"
PIN48=5f1c12431ecd544fe12ce31d12a5beebc9ecdc523bbaded60cc7fe49d7dbc8e3
mkdir -p "$OUTPUT"
"$PY" -I -B qualify.py "$BOOK47" "$SOURCE" "$KIT" "$BENCH" "$OUT/support/installed" \
    "$OUT/support/archive" landing.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R48/build.json"
cmp imports.json "$R48/imports.json"
cmp "$BOOK48" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK48" "$OUTPUT/checks/normal.ipynb"
player=("$BENCH" "$KIT" "$R48" "$PIN48")
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK47" "$BOOK48" "$PIN48")
"$PY" -I -B test_landing.py "${player[@]}" > "$OUTPUT/geometry.json"
"$PY" -I -B ../named-controls/language.py "${player[@]}" > "$OUTPUT/words.json"
"$PY" -I -B ../release-aim/test_aim.py "${player[@]}" > "$OUTPUT/aim.json"
"$PY" -I -B ../release-aim/parity.py "${player[@]}" > "$OUTPUT/parity.json"
"$PY" -I -B ../flight-time/test_flight.py "${player[@]}" > "$OUTPUT/flight.json"
"$PY" -I -B ../named-controls/equivalence.py "${player[@]}" ../flight-time/episodes --prior > "$OUTPUT/prior-words.json"
"$PY" -I -B regression.py "${player[@]}" ../named-controls/episodes --prior > "$OUTPUT/original.json"
"$PY" -I -B regression.py "${player[@]}" episodes > "$OUTPUT/equivalence.json"
"$PY" -I -B flight.py "$BENCH" ../named-controls/episodes --prior > "$OUTPUT/before.json"
"$PY" -I -B flight.py "$BENCH" episodes > "$OUTPUT/after.json"
for file in geometry words aim parity flight prior-words original equivalence before after
do
    cmp "$file.json" "$OUTPUT/$file.json" || exit 1
done
"$PY" -I -B live.py check "${common[@]}" .
"$PY" -I -B film.py "$BENCH" episodes "$OUTPUT/turn-in-midair.mp4" > "$OUTPUT/film.json"
```

### Run the comparison again

The ordinary pair uses the full 600 seconds and a 60-second checkpoint. Each late pair plays 60 seconds. A reproduction can vary with clock and renderer. The verifier records failed attempts in the run directory.

```bash
for delay in 0 250 450 650 850
do
    for role in parent candidate
    do
        if [[ $delay != 0 || $role != parent ]]
        then
            "$PY" -I -B capture.py "${common[@]}" "$OUTPUT" "$delay" "$role" || exit 1
        fi
        "$PY" -I -B live.py pack "${common[@]}" "$OUTPUT" "$delay" "$role" || exit 1
    done
done
"$PY" -I -B live.py summary "${common[@]}" "$OUTPUT"
"$PY" -I -B live.py check "${common[@]}" "$OUTPUT"
"$PY" -I -B regression.py "${player[@]}" "$OUTPUT/episodes" > "$OUTPUT/live-words.json"
```

### Four Kaggle samples

Use the same [returned reference archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip) as `RETURNED` and a matching renderer.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK48" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R48" "$OUTPUT/sample.json"
```
