# Read the button

The brief said “Tap Space to fire / split.” Revision 46 spent a minute on the title screen. I checked the log. It skipped all 299 turns. [Watch the 39-second comparison](../../../media/practice-demos/named-controls/read-the-button.mp4)

Revision 47 asked for a 100 ms tap at 0.2 seconds. The game pressed Space at 0.4. The first nine pictures matched across both players. Picture ten showed the launcher on the right. Another tap fired the shot and the next one split it. The first 18 points appeared by 6.8 seconds. [Frame numbers, inputs and receipts](film.json) · [Make the replay](film.py)

## Two new practice games

| Game | 46 at 1 min | 47 at 1 min | 46 at 10 min | 47 at 10 min |
| --- | ---: | ---: | ---: | ---: |
| JUJUMP | 18 | 439 | [18](episodes/jujump/parent.json) | [441](episodes/jujump/candidate.json) |
| REFLECTOR | 0 | 23 | [30](episodes/reflector/parent.json) | [177](episodes/reflector/candidate.json) |

Both players started JUJUMP. One second in, revision 46 requested another tap. Revision 47 waited one turn. Their pictures diverged at 1.3 seconds. Revision 46 pressed just twice in ten minutes. Revision 47 pressed 643 times. It hit 439 at 23.85 seconds, then took until the last second to beat that score.

In REFLECTOR the new player requested a 400 ms hold at 0.6 seconds. Its best score rose from 23 after one minute to 177 at 7 minutes 57.75 seconds. [First input differences and scores](episodes/summary.json)

## Four familiar games

| Game | 46 after 1 min | 47 after 1 min | Key presses by 46 and 47 |
| --- | ---: | ---: | ---: |
| DIVARR | [0](episodes/divarr/parent.json) | [244](episodes/divarr/candidate.json) | 0 → 125 |
| PARKING | [0](episodes/parking/parent.json) | [30](episodes/parking/candidate.json) | 0 → 118 |
| BWALLS | [0](episodes/bwalls/parent.json) | [1](episodes/bwalls/candidate.json) | 3 → 14 |
| DMISSILE | [0](episodes/dmissile/parent.json) | [19](episodes/dmissile/candidate.json) | 1 → 118 |

I counted 244 on DIVARR. A higher reading of 268 lasted one picture. I required two. BWALLS earned one point in the first two seconds and finished the minute with it.

## Selection

**Revision 47 is the new local candidate.** I required at least one win in each group and zero losses at the registered endpoints. It won all six. I replayed the same candidate observations with labels put back in the brief. All 7,194 physical actions matched, including 1,957 presses. [Compare both formats](equivalence.json) · [Comparison code](equivalence.py)

Across 48 minutes, fresh servers reproduced 14,388 of 14,388 replies from 57,552 frame observations and 14,376 receipts. All twelve recordings passed on the first attempt with zero invalid inputs. The slowest reply took 111.5 ms. The highest per-game 95th percentile for revision 47 was 7.7 ms. [Full results](episodes/summary.json) · [Cameras and inputs](episodes/)

## What changed

A player can press Space to start, tap it to fire and press it again to retry. The same key has three jobs. Revision 46 handled the bracketed gameplay label but could lose the gameplay instruction when I wrote it as a sentence. In BWALLS and DMISSILE it even got the first key press right. Watching only the start would have missed the bug.

Revision 47 reads commands from the end of the brief until the rest describes a complete opening. It checks that the keys agree, keeps gestures in order and passes the result to the existing timing code. A first start and a retry each have their own checks. The player sees pictures, the brief, clock and receipts. The organizer keeps the game names, seeds and score reader. [Player change](named-controls.patch)

### Same directions in two formats

I ran each opening with three sets of gameplay controls. An opening counts when all three select the expected plan and first action. All examples here use the same recorded opening observation. These counts measure reading the directions. [Revision 46](words46.json) · [Revision 47](words47.json) · [Run the check](language.py)

| Directions | 46, labels | 46, written | 47, labels | 47, written |
| --- | ---: | ---: | ---: | ---: |
| Start and retry | 42/56 | 2/56 | 42/56 | 42/56 |
| First start | 10/16 | 0/16 | 10/16 | 10/16 |

One extra command to open a map incorrectly triggered timed play in revision 46. Revision 47 had zero false retries on 56 adverse examples and zero starts on another 16. Four additional key examples and seven conflicts passed. Fourteen valid retry descriptions and six first starts still miss at least one expected plan.

### How I picked the games

I froze the players and selection rule before naming the two new games. After excluding 42 previously used games, the practice pool held four tap games and two hold games. The public comment number selected one in each group. Each got the same two sentences about starting and retrying from a previous test. The four familiar games kept their existing openings. I converted the gameplay labels to sentences mechanically. The two notebooks got identical wording, clocks and seeds within a game. Both ran headless in the local organizer. [Public freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8223864287) · [Pre-play registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8223868602) · [Exact controls and seeds](registration.json) · [Draw code](panel.py)

I used the best score visible in two consecutive pictures, starting with a confirmed zero. The game produced 20 images per second. In these runs each input took effect on the following four-frame boundary. The last observation came at 59.8 or 599.8 seconds. Each final reply has no following receipt. [Score reader](../one-key/counter.py) · [Recorder](capture.py) · [Checks](live.py)

### Earlier recordings and the four samples

A single instance matched fresh players on 9,568 replies over 32 earlier games, crossing 31 game resets. The earlier timing results matched on 315 pairs of delayed replies and 74 single delays. The two earlier aiming games retained every one of their 2,970 decisions in ten recordings with either wording. [History and delays](parity.json) · [Firing checks](aim.json) · [Flight timing](flight.json) · [Original cameras with both wordings](prior-words.json)

All 596 actions and 596 decision images from 30 seconds per Kaggle sample matched the returned reference. The slowest measured reply took 28.828 ms. Kaggle scores the public and private sets of 16 games separately. These practice points use each game's own units. [Sample checks](sample.json)

Two patch builds and the installed builder produced the same notebook, SHA-256 `a39fb69b3b03564b8a7904dbcfefa98b1063be13a95d2f6f74a63de042e98dd5`. All 25 qualification commands completed successfully, including 1,112 installed tests, 230 regressions, 13 restart checks and 77 road checks. [Build manifest](build.json) · [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl)

## Reproduce the comparison

Use the same Bash session and pinned dependencies as the [revision 46 rebuild](../flight-time/README.md#repeat-the-experiment). The practice cache stays with the organizer. The player receives the game brief, screenshots and the normal protocol fields. The notebook uses the existing offline dependencies.

```bash
cd "$BENCH/round-entry/named-controls"
RUN="$OUT/named-controls"
R47="$RUN/build/release"
BOOK47="$R47/sdcp-contest.ipynb"
PIN47=a39fb69b3b03564b8a7904dbcfefa98b1063be13a95d2f6f74a63de042e98dd5
mkdir -p "$RUN"
"$PY" -I -B qualify.py "$BOOK46" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" named-controls.patch "$RUN/build" "$RUN/checks"
cmp build.json "$R47/build.json"
cmp imports.json "$R47/imports.json"
cmp "$BOOK47" "$RUN/build/copy/sdcp-contest.ipynb"
cmp "$BOOK47" "$RUN/checks/normal.ipynb"
player=("$BENCH" "$KIT" "$R47" "$PIN47")
"$PY" -I -B language.py "$BENCH" "$KIT" "$R46" "$PIN46" > "$RUN/words46.json"
"$PY" -I -B language.py "${player[@]}" > "$RUN/words47.json"
"$PY" -I -B ../release-aim/parity.py "${player[@]}" > "$RUN/parity.json"
"$PY" -I -B ../release-aim/test_aim.py "${player[@]}" > "$RUN/aim.json"
"$PY" -I -B ../flight-time/test_flight.py "${player[@]}" > "$RUN/flight.json"
"$PY" -I -B equivalence.py "${player[@]}" ../flight-time/episodes --prior > "$RUN/prior-words.json"
"$PY" -I -B equivalence.py "${player[@]}" episodes > "$RUN/equivalence.json"
for file in words46 words47 parity aim flight prior-words equivalence
do
    cmp "$file.json" "$RUN/$file.json" || exit 1
done
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK46" "$BOOK47" "$PIN47")
"$PY" -I -B panel.py check "${common[@]}" .
"$PY" -I -B live.py check "${common[@]}" .
"$PY" -I -B film.py "$BENCH" episodes "$RUN/read-the-button.mp4" > "$RUN/film.json"
```

The archived registration uses the original qualification receipt, including measured execution times. For another live experiment, use the new receipt in `$RUN/checks`. Keep the original draw number to select the same two games.

```bash
"$PY" -I -B panel.py freeze "${common[@]}" "$RUN"
FREEZE=$("$PY" -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$RUN/freeze.json")
"$PY" -I -B panel.py register "${common[@]}" "$RUN" "$FREEZE" 8223864287
while read -r game role
do
    "$PY" -I -B capture.py "${common[@]}" "$RUN" "$game" "$role" || exit 1
    "$PY" -I -B live.py pack "${common[@]}" "$RUN" "$game" "$role" || exit 1
done < <(jq -r '.games | to_entries[] | .key as $g | .value.order[] | [$g, .] | @tsv' "$RUN/registration.json")
"$PY" -I -B live.py summary "${common[@]}" "$RUN"
"$PY" -I -B live.py check "${common[@]}" "$RUN"
"$PY" -I -B equivalence.py "${player[@]}" "$RUN/episodes" > "$RUN/alternate.json"
```

For the Kaggle samples use the [returned reference archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip) as `RETURNED`. Camera hash comparisons depend on the renderer.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK47" "$RUN/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$RUN/sample" "$R47" "$RUN/sample.json"
```
