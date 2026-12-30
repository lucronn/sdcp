# One plus two

Revision 41 started both games and won a point. Revision 42 scored 19 in DMISSILE and three in COUNT. The fourth question had three example symbols. I had just taught it to read two. [Watch the slowed comparison](../../../media/practice-demos/visual-cues/one-plus-two.mp4) · [Find each scene](film.json)

## Two live rematches

Both players got a minute in each game. I reused the earlier seeds, viewports and instructions and reversed the order of play within each game. These are local practice points. Kaggle runs all 32 competition games after a ranked submission and averages 16 for the public leaderboard.

| Practice game | R41 at 30 s | R42 at 30 s | R41 at 60 s | R42 at 60 s |
| --- | ---: | ---: | ---: | ---: |
| DMISSILE | 0 | 2 | 0 | 19 |
| COUNT | 1 | 2 | 1 | 3 |

In **DMISSILE** the first target appeared at the top edge of the screen. Revision 42 requested a tap at 4.00 seconds. The two games showed identical pictures through the tap at 4.20 seconds. The missile scored its first hit just after 12 seconds. The player kept using short taps every 0.40 seconds during the scoring run. Between 44.40 and 49.20 seconds the score jumped from three to 19. That run depended on how the missile’s arc lined up with a group of targets. The player still needs to steer toward individual targets. [Inspect the flight and both scores](episodes/games/dmissile/capture.json)

In **COUNT** both players got the first question right. The next one asked for triangles and diamonds together. There were two triangles, one diamond and a pink square. At 18.80 seconds the new player asked to tap. Space went down at 19.00, the first picture showing the point arrived at 19.05 and the next confirmed it. The player picked up another point for two diamonds, then missed the question with three colored squares. [Inspect the two runs](episodes/games/count/capture.json)

I regraded all 4,784 pictures and 1,192 receipts. Fresh notebook servers reproduced all 1,196 actions. The slowest relay took 22.577 ms. Both players completed both games on their first attempt. [Scores, decision times and replay checks](episodes/summary.json)

## What changed

**Two examples.** The old reader expected one colored example above the board. It skipped the question if it saw two. The first fix still missed three out of 32 development puzzles. JPEG compression could join two neighboring examples into one colored blob. I now use color to find the row and brightness to separate the edges. The player compares each board object against both examples, counts it at most once, then waits for two pictures showing the same answer. [Player changes](visual-cues.patch)

**Late movement.** In the earlier DMISSILE recording the title disappeared at 0.50 seconds. Revision 41 stopped looking for movement at 1.20 seconds. The first target arrived at 3.95 seconds. The new player keeps the first two times it saw a change. A timely transition from the title lets it wait for that second change. It still checks that the previous tap landed, the key came up and the controls agree. [Motion tests](motion.py)

I replayed the original start and seven variants with the picture timing changed. Revision 41 responded to **0/8**. Revision 42 responded to **8/8**. Both withheld input after the start in nine tests with a stationary screen, premature movement, stale pictures or bad receipts. Each player repeated its original behavior on the next game. [Earlier player](motion-parent.json) · [New player](motion-candidate.json)

## A fresh draw

I used seeds 17 and 24 during development. Then I fixed both notebooks and the tests before drawing another set using the [public comment number](https://github.com/lucronn/sdcp/issues/399#issuecomment-8219876234). Each of the 32 questions had two different examples. The answers ranged from two to five, with eight questions per answer. Every board had at least one distractor. I varied the example order, spacing, positions, color, JPEG quality and counter timing. The referee supplied the images after the opening of a recorded practice game. It checked the number when Space would go down, four game frames after the request. [Generator and referee](boards.py) · [Frozen inputs](freeze.json) · [Draw](registration.json)

| Result | Revision 41 | Revision 42 |
| --- | ---: | ---: |
| Correct answers on new boards | 0/32 | 32/32 |
| Incorrect taps on new boards | 0 | 0 |
| Withheld on duplicate examples or unreadable counters | 32/32 | 32/32 |
| Correct on eight earlier pairs | 0/8 | 8/8 |

The old player skipped every new question. The new one got all 32 right when the tap landed. Both produced identical results on a second run of their own tests. [Earlier answers](boards-parent.json) · [New answers](boards-candidate.json)

I previously counted eight two-example questions as invalid. Then COUNT showed me one in an actual game. I regraded those eight as sums and kept them separate from the new draw. The referee preserved every original JPEG from zero through five and added an interval for six.

## What happens when a reply runs late?

I replayed the previous one-minute COUNT recording where a delayed reply cost the player a turn. Revision 42 still answered the first question at 4.80 seconds and requested the second tap at 19.00 seconds. I then delayed another reply. If three was still on screen at 21.20 seconds, the player answered. If it was gone at 22.00 seconds, it waited. A separate test showed the right number in only the last picture. The player waited for confirmation. [Reproduce the timing checks](question.py) · [Revision 41](question-parent.json) · [Revision 42](question-candidate.json)

I ran the two delays at every eligible position in the earlier recordings. There were 241 positions across 11 games. All 241 received two 200 ms delays. For 76 of those positions there was enough room before the next press to try a 200 ms delay followed by a 400 ms delay too. That makes **317 tests**. [Replay code](intervals.py)

| Matched the player's ordinary decisions | Revision 41 | Revision 42 |
| --- | ---: | ---: |
| Next press | 316/317 | 317/317 |
| Through the last comparable decision | 314/317 | 317/317 |
| Space still down across both delays | 62/62 | 62/62 |

In SCAFFOLD the only movement arrived in the earlier pictures, exactly one turn before the next hold was due. The new player kept that beat. In TTFENCE two changes arrived together in the earlier pictures. Using the time those changes happened let the player recognize the restart and keep its rhythm. Both delay schedules now match. [Revision 41](intervals-parent.json) · [Revision 42](intervals-candidate.json)

Revision 42 matched through the end of the minute in 315 cases. The two COUNT cases stop at frame 376, when the player now answers a question the recording skipped. Each delayed run had to make that same new choice. The 317 tests included 49,110 decisions after the first simulated delay.

I also repeated the [single-delay tests](single.json) and [damaged receipt and picture tests](faults.json). All eligible presses matched at each of seven delays from 10 to 600 ms. The player withheld further input on all 53 damaged histories.

## Carrying state between games

I fed the same 32 archived minutes to one player with 31 clock resets and a fresh player for each game. All 9,568 decisions matched between those two methods. Compared with revision 41, only COUNT and DMISSILE changed. The two players made identical decisions on all the packets in the other 30 histories. The player also retained the original 32 single-example answers and withheld all 24 incomplete ones.

Several of those recordings came from older players. Only 13 matched every recorded action. Across all 32, 4,399 decisions preceded the first difference or reached the end with every action matching. Later fixed packets test repeatability and resets. I use the live runs to measure the points. [Replay code](history.py) · [First differences and checks](history.json)

## Rebuild the notebook

Follow the [revision 41 setup and rebuild](../late-skip/README.md#rebuild-the-notebook) through its comparison of `instructions-candidate.json`. Keep the same shell open with Python 3.12, the organizer kit, practice cache, benchmark checkout, recovered source, support folders and revision 41 notebook.

```sh
cd "$BENCH/round-entry/visual-cues"
R42="$OUT/r42/release"
BOOK42="$R42/sdcp-contest.ipynb"
PIN42=4d936c0dcf5f2eb60669215dce12bd013a7e250a60af895982861c9ae8bd2222
"$PY" -I -B qualify.py "$BOOK41" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" visual-cues.patch "$OUT/r42" "$OUT/checks42"
cmp build.json "$R42/build.json"
cmp imports.json "$R42/imports.json"
cmp "$BOOK42" "$OUT/checks42/normal.ipynb"
cmp "$BOOK42" "$OUT/r42/copy/sdcp-contest.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks42/instructions-candidate.json"
```

All 25 commands passed. The standard builder and both patch builds wrote the same 762,821 bytes. The install restored all 34 modules in clean and stale folders. I checked 1,112 installed tests, 230 regressions, 13 restart checks, the delayed road crossing, 77 road tests and the earlier instruction decks. [Qualification](checks/qualification.json) · [Command record](checks/commands.jsonl)

## Repeat the comparisons

```sh
SEED=8219876234
compare() {
    role=$1
    build=$2
    pin=$3
    for test in motion question intervals
    do
        "$PY" -I -B "$test.py" "$BENCH" "$KIT" "$build" "$pin" > "$OUT/$test-$role-42.json"
        cmp "$test-$role.json" "$OUT/$test-$role-42.json"
    done
    "$PY" -I -B boards.py "$BENCH" "$KIT" "$build" "$pin" "$SEED" > "$OUT/boards-$role-42.json"
    cmp "boards-$role.json" "$OUT/boards-$role-42.json"
}
compare parent "$R41" "$PIN41"
compare candidate "$R42" "$PIN42"
"$PY" -I -B history.py "$BENCH" "$KIT" "$R42" "$PIN42" > "$OUT/history42.json"
"$PY" -I -B ../late-skip/test_faults.py "$BENCH" "$KIT" "$R42" "$PIN42" > "$OUT/faults42.json"
"$PY" -I -B ../late-skip/skip_delay.py "$BENCH" "$KIT" "$R42" "$PIN42" > "$OUT/single42.json"
cmp history.json "$OUT/history42.json"
cmp faults.json "$OUT/faults42.json"
cmp single.json "$OUT/single42.json"
```

## Regrade the original cameras

The registration uses the checked-in qualification record, which includes measured running times. The verifier restores the archived JPEGs and request stream, recomputes both scores and sends the requests to fresh notebook servers. [Capture and replay](live.py) · [Original cameras](episodes/games)

```sh
LOCK=a416644f9f52a4949a4899f426829e5b0baa28817197b9d866aace484a1b36d7
DRAW=9838e9cb725574231376b3531160677000147f37c7cb885353e92bc8ada9c87b
PLAN="$OUT/plan42"
play() {
    mode=$1
    shift
    "$PY" -I -B live.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK41" "$BOOK42" "$PLAN" "$@"
}
play freeze
cmp freeze.json "$PLAN/freeze.json"
play register "$LOCK" "$SEED"
cmp registration.json "$PLAN/registration.json"
play check "$DRAW" "$PWD/episodes"
"$PY" -I -B film.py "$BENCH" "$OUT/one-plus-two.mp4" > "$OUT/film42.json"
```

To capture new minutes, use an empty output directory. Technical failures stay in the ledger. After checking a failed capture, append `--retry-invalid` to the corresponding capture command to repeat the attempt.

```sh
NEW="$OUT/episodes42"
play capture "$DRAW" "$NEW" count
play capture "$DRAW" "$NEW" dmissile
play summary "$DRAW" "$NEW"
play check "$DRAW" "$NEW"
```
