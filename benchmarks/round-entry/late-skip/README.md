# One missed turn

I held one reply from each player for a quarter of a second. Revision 40 took the rest of the minute off. [Watch the 79-second replay](../../../media/practice-demos/late-skip/one-missed-turn.mp4) · [See the timing of each shot](film.json)

In COUNT the player has to spot all the diamonds, then press Space when the counter reaches that number. There was one diamond. The counter reached one while both replies were in transit.

| One minute of COUNT | Revision 40 | Revision 41 |
| --- | ---: | ---: |
| Time the delayed reply took, including the extra 250 ms | 258 ms | 261 ms |
| Next decision at 4.80 s | Skip | Tap Space for 100 ms |
| Points visible by 30 s | 0 | 1 |
| Points visible by 60 s | 0 | 1 |

I ran both notebooks against the same practice game and seed. At 4.40 s both players saw zero and chose to skip. Both missed the 4.60 s turn. At 4.80 s they received eight pictures. Revision 41 checked that one was still on screen and asked to tap. The two runs had identical pictures through 5.00 s, when the game applied the tap. The score changed at 5.05 s and stayed at one in the next picture. [Inspect both receipts and the scores](live.json)

The second question asked for triangles and diamonds together. Two triangles and one diamond made three. Revision 41 watched the counter go right past it. These are practice points. Kaggle runs 32 games per submission and averages 16 of them for the public score.

I replayed all 596 requests through fresh notebook servers. Every action matched. The two runs include 594 receipts and 2,392 pictures. [Regrade the runs](#regrade-the-live-cameras)

## One late reply

Revision 40 expected its next observation exactly four frames later. It treated a later observation as a broken sequence and stopped pressing keys for the round. I changed that check to read the actual receipt. When the delayed action is a skip, the current key keeps its original release time. When the press itself arrives late, its hold starts on the frame where the game applied it.

The player gets four recent pictures and up to eight earlier ones. It checks the timestamps, reads the pictures in order and acts on the current opportunity. It can use earlier motion to recognize that play began. Two equal readings only confirm points if their frames are consecutive. [Player change](late-skip.patch)

I used 15 recordings where revision 40 reproduced every original move. Thirteen had room for a late skip with another press still to come. I delayed one skip between two presses and let the organizer’s clock and history sampler reconstruct the next observation. Every omitted decision had to be a skip too. I stopped at the first difference or the next planned press.

| Injected reply time | Revision 40 matched the next press | Revision 41 matched the next press |
| --- | ---: | ---: |
| 10 ms | 13/13 | 13/13 |
| 199 ms | 13/13 | 13/13 |
| 200 ms | 0/13 | 13/13 |
| 251 ms | 0/13 | 13/13 |
| 399 ms | 0/13 | 13/13 |
| 400 ms | 0/12 | 12/12 |
| 600 ms | 0/11 | 11/11 |

In this replay I started the clock on the pictured frame and let one frame render before the reply. The live driver hands over the observation after more rendering, which can move the boundary earlier. The 199 and 200 ms rows illustrate one clock alignment. [Timing experiment](skip_delay.py) · [Revision 40](skip-parent.json) · [Revision 41](skip-candidate.json)

The first fix got 12/13 at 200 ms. The missed game was TTFENCE. Two changes happened between turns, then the new board sat still. With a long delay, the sampled history could even omit the intermediate picture. I let the player remember the transition and use its existing one-second pause rule for games with tap and retry instructions.

## Two late replies

I checked the first qualifying interval per game and the first distinct interval where the key was still down after both replies. This selected 13 cases from 241 eligible intervals for two 200 ms delays and 10 from 76 for 200 followed by 400 ms. Four cases kept the key down through both delays.

Revision 40 missed the next press in **23/23** cases. Revision 41 matched that press and every remaining action in **23/23**, with **6,821** comparisons across the selected replays. The same games can appear in both groups. Matching a recording tells me the player resumed its previous behavior. The live rematch measures the point. [Selection and replay](repeat.py) · [Revision 40](repeat-parent.json) · [Revision 41](repeat-candidate.json)

## When to wait

In two tests the reply took 64 game frames to arrive. The same answer had appeared during both gaps. At 7.20 seconds it was still on screen and the player tapped. At 7.60 it was gone and the player waited. In LIFTUP a delayed 400 ms hold started at 1.00 s and ended at 1.40 s. The next hold request came at 1.60 s.

Five contradictory packets got through my first version. I tightened the timestamp, tool and key release checks. The final build withheld further presses on all 53 damaged histories. [Tests using recorded pictures and edited packets](test_faults.py) · [Results](faults.json)

I replayed 32 original one-minute histories through a single player, starting its clock over for each game. Tool names and parameters matched a fresh player for each game and matched revision 40 on all **9,568** decisions. The older pictures follow the actions made when the recordings were taken. This checks for unintended changes and state carried between games. [Verification code](unchanged.py) · [Per-game results](unchanged.json)

## Rebuild the notebook

Follow the [revision 40 setup and rebuild](../still-questions/README.md#rebuild-the-notebook) through the comparison of `counter40.json`. Keep the same shell open for Python 3.12, the organizer kit, the practice cache, source and support folders, benchmark checkout and previous notebook.

```sh
cd "$BENCH/round-entry/late-skip"
R41="$OUT/r41/release"
BOOK41="$R41/sdcp-contest.ipynb"
PIN41=5832329e62791ba174fd8cda276aa993cfbe95a12a02aeaffc1d26d364760810
"$PY" -I -B qualify.py "$BOOK40" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" late-skip.patch "$OUT/r41" "$OUT/checks41"
cmp build.json "$R41/build.json"
cmp imports.json "$R41/imports.json"
cmp "$BOOK41" "$OUT/r41/copy/sdcp-contest.ipynb"
cmp "$BOOK41" "$OUT/checks41/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks41/instructions-candidate.json"
```

All 25 commands passed. The normal builder and two patch builds produced the same 762,057 bytes. Clean and stale installations each restored all 34 modules. I checked 1,112 installed tests, 230 regressions, 13 restart cases, a delayed road crossing, 77 road tests and the earlier instruction decks. The 144 timing cases, 96 opening actions, 46 focused checks and the previous counter and launch comparisons matched. [Qualification](checks/qualification.json) · [Commands and timings](checks/commands.jsonl)

## Repeat the timing experiments

```sh
compare() {
    role=$1
    build=$2
    pin=$3
    "$PY" -I -B skip_delay.py "$BENCH" "$KIT" "$build" "$pin" > "$OUT/skip-$role.json"
    "$PY" -I -B repeat.py "$BENCH" "$KIT" "$build" "$pin" > "$OUT/repeat-$role.json"
    cmp "skip-$role.json" "$OUT/skip-$role.json"
    cmp "repeat-$role.json" "$OUT/repeat-$role.json"
}
compare parent "$R40" "$PIN40"
compare candidate "$R41" "$PIN41"
"$PY" -I -B test_faults.py "$BENCH" "$KIT" "$R41" "$PIN41" > "$OUT/faults41.json"
"$PY" -I -B unchanged.py "$BENCH" "$KIT" "$R41" "$PIN41" > "$OUT/unchanged41.json"
cmp faults.json "$OUT/faults41.json"
cmp unchanged.json "$OUT/unchanged41.json"
```

## Regrade the live cameras

The freeze uses the checked-in qualification record because that record includes runtime measurements. The check restores the recorded pictures and receipts, recomputes both point totals and replays the exact requests through fresh notebook servers. [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8219318409) · [Frozen conditions](freeze.json) · [Capture and referee](live.py) · [Original pictures](live-pictures.tar.xz)

```sh
LOCK41=c54024287179daebbee0da7fc3f8c4ee9d3501da49814ae00b6108ef37680f71
live() {
    mode=$1
    shift
    "$PY" -I -B live.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK40" "$BOOK41" "$@"
}
live freeze "$OUT/plan41"
cmp freeze.json "$OUT/plan41/freeze.json"
live check "$PWD" "$LOCK41"
"$PY" -I -B film.py "$BENCH" "$OUT/one-missed-turn.mp4" > "$OUT/film41.json"
```

To run a new pair, use its own empty plan and capture directories. The recording ledger resumes the first valid run per player. After inspecting a technical failure, append `--retry-invalid` to repeat that attempt.

```sh
live freeze "$OUT/new41"
live capture "$OUT/new41" "$LOCK41" "$OUT/captures41"
live check "$OUT/new41" "$LOCK41"
```
