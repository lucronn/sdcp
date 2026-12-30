# One diamond

Revision 39 saw the right answer and missed it. Revision 40 tapped Space when the counter reached one. The next question exposed a mistake in my test. [Watch the side-by-side recording](../../../media/practice-demos/still-questions/one-diamond.mp4)

## Two live rematches

I used the same instructions, viewports and seeds as [the previous comparison](../first-round/README.md). I reversed which player went first in each game and ran both for one minute through the competition interface. These are visible points in local practice games. Kaggle calculates leaderboard scores in its own 32-game evaluation.

| Game | 30 s, R39 / R40 | 60 s, R39 / R40 | Presses, R39 / R40 |
| --- | ---: | ---: | ---: |
| COUNT | 0 / 1 | 0 / 1 | 1 / 2 |
| DMISSILE | 0 / 0 | 0 / 0 | 0 / 1 |

**COUNT.** Both players saw the same first 96 pictures. One diamond matched the example. The counter went from zero to one at 4.45 s. The next observation arrived at 4.60 s. Revision 40 requested a 100 ms tap and Space went down at 4.80 s. The score changed at 4.85 s. The next frame confirmed the point at 4.90 s. Revision 39 waited.

The next question asked for both triangles and diamonds. The board held two triangles, one diamond and a square. At 18.75 s the counter reached three. Revision 40 waited because I had required exactly one example. The game displayed the correct answer, three, after the miss.

**DMISSILE.** Revision 39 stayed on the title screen. Revision 40 pressed at 0.20 s and the game received the tap at 0.40 s. The title changed to a playfield at 0.50 s. The same picture then appeared for 69 consecutive frames. The next change came at 3.95 s, long after the general play routine had stopped waiting at 1.00 s. It never fired.

The rematch target was one win and zero losses. Both checkpoints gave the same result. All four minutes ran successfully on the first attempt. I verified 4,784 pictures, 1,196 decisions and 1,192 following receipts. The last reply of a game has no subsequent observation. The maximum relay was 20.119 ms. [Actions and scores](episodes/summary.json) · [Frames and timestamps](film.json)

## What changed

Revision 39 needed two changes on screen by the end of the first second. The counter sat still for almost four seconds. I gave the new player a specific way to handle a tap-to-stop instruction. It finds the colored example above the board, reads the number beside it, counts the matching symbols below and remembers the answer. The displayed number has to match in two consecutive pictures. A delivered answer disarms the player until a new board shows zero.

The first reader compared the colored outlines. It solved 20 of the 32 development puzzles, answered two incorrectly and skipped ten. JPEG compression blurred the colors enough to make identical rings look different. I kept color for locating each symbol, used brightness to find the edges and allowed a one-pixel difference on an 18 × 18 comparison. This version solved all 32 development puzzles. I used seed 17 for tuning. [Player changes](still-questions.patch) · [Recorded decision and fault tests](counter.json)

## A new set of questions

I froze the code before drawing another 32 layouts. Each question appeared with one to four matching symbols, with eight questions per answer. The tests vary positions, shapes, colors, distractors, JPEG quality and how long the counter waits before moving. The player receives the recorded COUNT brief and opening. From frame 10 onward a generator supplies the pictures. Only the referee sees the answer key. It takes the first answer, advances four frames and checks which number was visible when the tap would land. Both revisions received the same questions. Two runs produced byte-identical reports per revision. [Generator and referee](puzzles.py) · [Revision 39](puzzles-parent.json) · [Revision 40](puzzles-candidate.json)

| Test | Revision 39 | Revision 40 |
| --- | ---: | ---: |
| Correct on single-example questions | 0/32 | 32/32 |
| Wrong answers on those questions | 0 | 0 |
| Skipped those questions | 32 | 0 |
| Skipped boards with an absent example, missing counter or covered counter | 24/24 | 24/24 |
| Skipped boards showing two examples | 8/8 | 8/8 |

I had registered all 32 altered boards as cases where a tap would be wrong. Both players skipped all 32, so revision 40 met the registered target of 28 correct and zero control taps. **I got the last eight cases wrong.** The live game used two examples to ask for the combined count. I kept the original grading and show the eight separately. The 32 correct answers measure a single-example task in a familiar format.

## One word kept the player on the title screen

The previous player read “Launch” as another instruction to start the game. The new one first checks for an independent start command and a single, bare tap or press label. A separate hold can still mean turn. I tried eight openings with Launch and then with Fire. Launch went from 0/8 to 8/8. Both versions tapped in all eight Fire tests and withheld input for all 20 conflicts. [Paired wording tests](gestures.py) · [Revision 39](gestures-parent.json) · [Revision 40](gestures-candidate.json)

## Does the player carry state into another game?

Both installed players repeated all 598 of their own live decisions. Then I compared a single revision 40 player against a fresh instance for each of 32 different one-minute practice recordings, starting with the two rematches. All 9,568 tool and parameter pairs matched across the 31 game changes. In 17 older recordings the player chose a different move from the archived player. Later frames follow those archived moves. I use the older recordings only to check state carryover. [Revision 39 replay](replay-parent.json) · [Revision 40 replay](replay-candidate.json) · [Verification code](replay.py)

## Rebuild the notebook

Follow the [revision 39 setup and rebuild](../first-round/README.md#rebuild-the-notebook) through the comparison of `probe.json`. Keep the same shell open for the Python 3.12 environment, organizer kit, practice game cache, recovered source and support folders, benchmark checkout and previous notebook.

```sh
cd "$BENCH/round-entry/still-questions"
R40="$OUT/r40/release"
BOOK40="$R40/sdcp-contest.ipynb"
PIN40=f463acef98bc43e866474eaf1798a9473840e4f615ab5ac3ad98a80ddd41f159
"$PY" -I -B qualify.py "$BOOK39" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" still-questions.patch "$OUT/r40" "$OUT/checks40"
cmp build.json "$R40/build.json"
cmp imports.json "$R40/imports.json"
cmp "$BOOK40" "$OUT/r40/copy/sdcp-contest.ipynb"
cmp "$BOOK40" "$OUT/checks40/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks40/instructions-candidate.json"
"$PY" -I -B ../first-round/test_play.py "$BENCH" "$KIT" "$R40" "$OUT/retained40.json" "$PIN40"
cmp retained.json "$OUT/retained40.json"
"$PY" -I -B test_counter.py "$BENCH" "$KIT" "$R40" "$PIN40" > "$OUT/counter40.json"
cmp counter.json "$OUT/counter40.json"
```

Three builds produced the same 760,701 bytes. Clean and stale installations both restored 34 modules. All 1,112 installed tests, 230 regression tests, 13 restart checks, the delayed road crossing and 77 road checks passed. The 144 timing cases, three instruction decks, 96 earlier openings and 46 earlier checks passed. I also checked 11 faults, a clock reset and two constructed follow-ups to the first recorded answer. [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl) · [Earlier decisions](retained.json) · [Counter checks](counter.json) · [Player patch](still-questions.patch)

## Reproduce the draw and decisions

I fixed both players, the generator, the two rematches and the referee, then used the public comment number as the seed. Recreating the original freeze uses the checked-in qualification receipt, which contains measured run times. [Public commitment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8218458475) · [Frozen inputs](freeze.json) · [Registration](registration.json)

```sh
PLAN="$OUT/plan40"
LOCK=1037790a4b6a9fe4630378631c325d0384bed1f4dff73891aa966e78819a9786
DRAW=27ca9a9449327a944b21320f7176fe9f03ec34fcd2ebee254af675c8f30e9be4
SEED=8218458475
panel() {
    mode=$1
    shift
    "$PY" -I -B panel.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK39" "$BOOK40" "$PLAN" "$@"
}
panel freeze
cmp freeze.json "$PLAN/freeze.json"
panel register "$LOCK" "$SEED"
cmp registration.json "$PLAN/registration.json"
decisions() {
    role=$1
    build=$2
    pin=$3
    "$PY" -I -B gestures.py "$BENCH" "$KIT" "$build" "$pin" > "$OUT/gestures40-$role.json"
    "$PY" -I -B puzzles.py "$BENCH" "$KIT" "$build" "$pin" "$SEED" > "$OUT/puzzles40-$role.json"
    cmp "gestures-$role.json" "$OUT/gestures40-$role.json"
    cmp "puzzles-$role.json" "$OUT/puzzles40-$role.json"
}
decisions parent "$R39" "$PIN39"
decisions candidate "$R40" "$PIN40"
```

## Verify both rematches

The original organizer requests include four JPEGs per decision. The referee checks received inputs, key state, timing and pictures through the first different delivery. It credits the highest score or high score visible on two consecutive frames. The last decisions before the checkpoints occur at 29.8 and 59.8 seconds. For this comparison I required every relay to finish within 200 ms. Kaggle allows a slower reply to land later. [Measurement code](play.py) · [Counter reader](../one-key/counter.py) · [Recorded cameras](episodes/games)

```sh
games() {
    mode=$1
    shift
    "$PY" -I -B play.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK39" "$BOOK40" "$PLAN" "$DRAW" "$@"
}
games check episodes
"$PY" -I -B replay.py "$BENCH" "$KIT" "$R39" parent > "$OUT/replay39.json"
"$PY" -I -B replay.py "$BENCH" "$KIT" "$R40" candidate --extended > "$OUT/replay40.json"
cmp replay-parent.json "$OUT/replay39.json"
cmp replay-candidate.json "$OUT/replay40.json"
```

For a new live comparison use an empty directory. If an attempt fails a technical check, inspect the saved failure and repeat that capture with `--retry-invalid`. Repeating a completed capture regrades the stored game.

```sh
NEW="$OUT/episodes40"
games capture "$NEW" count
games capture "$NEW" dmissile
games summary "$NEW"
games check "$NEW"
```

## Render the film

The side-by-side footage uses the original JPEGs. I added magnified crops and outlines to explain the shape comparison. The request labels come from the replies. The Space indicator shows the key state in the delivered program. Playback slows to a quarter of game speed during the action. [Renderer](film.py) · [Scene times and picture hashes](film.json)

```sh
"$PY" -I -B film.py "$BENCH" "$OUT/one-diamond.mp4" > "$OUT/film40.json"
```
