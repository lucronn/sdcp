# Wait one turn

At 8 seconds both players could see the same shot. The old one started charging. The new one waited 200 milliseconds. One of them got to fire again. [Watch the 37-second replay](../../../media/practice-demos/flight-time/wait-one-turn.mp4) · [See the frames and prediction](film.json)

## Why wait

SDCP measured the shot moving up 17 pixels in four consecutive pictures, 0.15 seconds apart from first to last. At that speed, starting a one-second hold immediately would release while the shot was still about 19 pixels from the edge. The actual distance at release was 16. The old player got no new shot. The new player skipped one decision, checked again and released just as the screen cleared. A new shot appeared in the next frame. Distances use SDCP’s 320-pixel-wide view. [Original recordings and inputs](episodes/mortar/0/capture.json) · [Player change](flight-time.patch)

I counted visible launches over the first 40 seconds of all five MORTAR recordings. Each release needed four subsequent pictures inside the window. The new player pressed less and fired more. [Every release](departures.json) · [How I counted](departures.py)

| Five openings combined | Revision 45 | Revision 46 |
| --- | ---: | ---: |
| Gameplay releases | 164 | 134 |
| Visible launches | 84 | 111 |
| Median time between launches | 2.4 s | 1.6 s |
| One-second holds ending with a shot still visible | 70 | 13 |
| New launches from those holds | 0 | 0 |
| One-second holds ending after clearance | 69 | 96 |
| New launches after clearance | 69 | 96 |

The first pilot scored 20 in the ordinary opening. It also mistook an older shot for a current one when I shifted its timestamps. I checked the position against the delivered release and let the player look again when a charge took effect. The second pilot scored 27. I froze those bytes before comparing the delayed runs. [Recorded criteria](https://github.com/lucronn/sdcp/issues/399#issuecomment-8222956688) · [Stale frames, refusals and resets](flight.json)

## One minute

Revision 46 won **10 of 10** against revision 44, the selected reference. Against revision 45 it won five and tied five. Each row adds one delay to the first gameplay press at frame 12. The games kept moving. The time in the first column is the extra delay on that one reply. [All ten comparisons](episodes/summary.json)

| Extra delay | MORTAR 44 → 45 → 46 | THROWM 44 → 45 → 46 |
| --- | ---: | ---: |
| Ordinary play | [14 → 22 → 27](episodes/mortar/0/capture.json) | [31 → 41 → 41](episodes/throwm/0/capture.json) |
| 250 ms | [19 → 18 → 36](episodes/mortar/250/capture.json) | [28 → 40 → 40](episodes/throwm/250/capture.json) |
| 450 ms | [10 → 18 → 38](episodes/mortar/450/capture.json) | [31 → 39 → 39](episodes/throwm/450/capture.json) |
| 650 ms | [19 → 18 → 27](episodes/mortar/650/capture.json) | [28 → 34 → 34](episodes/throwm/650/capture.json) |
| 850 ms | [22 → 17 → 27](episodes/mortar/850/capture.json) | [31 → 34 → 34](episodes/throwm/850/capture.json) |

Revision 44 still scored first in every MORTAR opening. The first points for revision 46 appeared between 35.55 and 44 seconds. The older reference took 26.35 to 30.8 seconds.

I ran fresh MORTAR games for revision 46. For THROWM a new server reproduced every action on revision 45’s original recordings. The three players matched all 8,910 replies across 35,808 picture observations and 8,880 receipts. The final reply of each run has no following observation. There were zero invalid attempts or input errors. [Recorder](capture.py) · [Verification](live.py)

## Ten minutes

**Revision 46 replaces revision 44 as the local candidate.** It met the short-run rule, beat 230 with and without the extra delay and retained the THROWM result on exact replay. Revision 45 had missed the short-run limit of two losses. It still has the best ten-minute MORTAR scores. The new player finished 6 points behind it at ordinary timing and 55 behind it with the late reply. [Selection and comparisons](ten-minutes/summary.json) · [Earlier decision](../release-aim/README.md)

![The nine confirmed score readings and their game times](ten-minutes/scorecards.png)

Each column gives the highest confirmed reading by that minute. In the ordinary MORTAR run, revision 46 led revision 45 through minute nine. With one late reply it had 39 points at minute two against 89. These are single runs per condition on a fixed seed.

| Game and revision | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [MORTAR · 44](ten-minutes/mortar/0/r44/capture.json) | 14 | 17 | 18 | 18 | 18 | 27 | 81 | 131 | 166 | 230 |
| [MORTAR · 45](ten-minutes/mortar/0/r45/capture.json) | 22 | 79 | 97 | 143 | 208 | 215 | 308 | 364 | 432 | 595 |
| [MORTAR · 46](ten-minutes/mortar/0/r46/capture.json) | 27 | 96 | 119 | 163 | 225 | 232 | 328 | 387 | 435 | 589 |
| [MORTAR +1.05 s · 44](ten-minutes/mortar/1050/r44/capture.json) | 17 | 18 | 18 | 18 | 18 | 27 | 81 | 131 | 166 | 230 |
| [MORTAR +1.05 s · 45](ten-minutes/mortar/1050/r45/capture.json) | 25 | 89 | 109 | 162 | 223 | 230 | 321 | 378 | 436 | 609 |
| [MORTAR +1.05 s · 46](ten-minutes/mortar/1050/r46/capture.json) | 26 | 39 | 115 | 158 | 215 | 221 | 316 | 365 | 428 | 554 |
| [THROWM · 44](ten-minutes/throwm/0/r44/capture.json) | 31 | 31 | 31 | 39 | 122 | 134 | 134 | 134 | 134 | 134 |
| [THROWM · 45](ten-minutes/throwm/0/r45/capture.json) | 41 | 112 | 257 | 367 | 456 | 456 | 456 | 456 | 456 | 456 |
| [THROWM · 46](ten-minutes/throwm/0/r46/capture.json) | 41 | 112 | 257 | 367 | 456 | 456 | 456 | 456 | 456 | 456 |

The delayed run adds 1.05 seconds on frame 12. The reply took effect at frame 36 for all three players. The ordinary recordings matched their own first 299 actions and 1,196 images from the one-minute runs. Across nine player comparisons, fresh servers matched all 26,976 decisions with zero input errors. The THROWM result for revision 46 reuses the same recording after all 2,999 replies matched. [Long-run verifier](duration.py)

## Same instruction, different wording

“Hold Space to adjust distance. Release Space to fire.” Revision 45 needed separate bracketed labels to recognize that instruction. The plain version diverged on the fifth decision in every recording. I stopped each comparison there. The new player reads both forms from the same validated key and gesture pair. It matched **2,970 of 2,970** decisions, including the angle game. It declined the new behavior on all 18 conflicting or unrelated examples. [Before](words45.json) · [After](words46.json) · [Wording checks](wording.py)

## Other games and checks

One continuous player matched fresh instances on 9,568 decisions from 32 earlier practice recordings. In 30 games its replies matched revision 44 throughout. For MORTAR and THROWM the first change came at frame 20. Later pictures on the older paths test reset behavior only. The 315 reachable paired delays and 74 single delays matched. Two pairs and 14 singles fell beyond the changed inputs. [Replay audit](parity.json) · [Previous aiming tests](aim.json) · [Flight tests](test_flight.py)

I ran the four Kaggle samples for 30 seconds each with one agent. All 596 actions and 596 decision images matched the previously scored build. The sample runs check compatibility. These two practice games give raw points, and the competition averages normalized results over different games. [Four sample checks](sample.json) · [Reference archive and method](../../unfamiliar-game-coverage/README.md)

The two patch builds and the normal builder produced the same 767,545-byte notebook. All 25 qualification commands passed, including 1,112 installed tests, 230 regressions, 13 restart tests and 77 road checks. Only the player changed among 34 installed modules. [Build](build.json) · [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl)

## Repeat the experiment

Follow the [revision 45 rebuild](../release-aim/README.md#rebuild-the-player) in the same Bash shell. Keep the matching builder, source, licenses, Python environment and cache. The new player uses the same offline dependencies.

```bash
cd "$BENCH/round-entry/flight-time"
R46="$OUT/r46/release"
BOOK46="$R46/sdcp-contest.ipynb"
PIN46=f3adbbfa91a902505b2d66a3630846a2a656e35c928b2cdcefae46396b3910e8
"$PY" -I -B qualify.py "$BOOK45" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" flight-time.patch "$OUT/r46" "$OUT/checks46"
cmp build.json "$R46/build.json"
cmp imports.json "$R46/imports.json"
cmp "$BOOK46" "$OUT/r46/copy/sdcp-contest.ipynb"
cmp "$BOOK46" "$OUT/checks46/normal.ipynb"
player=("$BENCH" "$KIT" "$R46" "$PIN46")
"$PY" -I -B test_flight.py "$BENCH" "$KIT" "$R45" "$PIN45" > "$OUT/flight45.json"
"$PY" -I -B test_flight.py "${player[@]}" > "$OUT/flight.json"
"$PY" -I -B ../release-aim/test_aim.py "${player[@]}" > "$OUT/aim.json"
"$PY" -I -B ../release-aim/parity.py "${player[@]}" > "$OUT/parity.json"
"$PY" -I -B wording.py "$BENCH" "$KIT" "$R45" "$PIN45" ../release-aim/episodes > "$OUT/words45.json"
"$PY" -I -B wording.py "${player[@]}" episodes > "$OUT/words46.json"
"$PY" -I -B departures.py "$BENCH" "$KIT" . > "$OUT/departures.json"
for file in flight45 flight aim parity words45 words46 departures
do
    cmp "$file.json" "$OUT/$file.json" || exit 1
done
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK44" "$BOOK45" "$BOOK46" "$PIN46")
"$PY" -I -B live.py check "${common[@]}" .
"$PY" -I -B film.py "$OUT/wait-one-turn.mp4" > "$OUT/film46.json"
```

The [edit list](film.json) includes the original picture hashes and timings. Encoder output can differ across machines. The [motion audit](departures.py) uses the first 40 seconds of the five recordings and requires four pictures after each release.

### Check the full runs

First reproduce [the four earlier ten-minute recordings](../release-aim/README.md#repeat-the-ten-minute-follow-up) under `$OUT/long45` with the play and check commands at the end of that report. A fresh recording has its own relay times. The verifier checks its picture ledger, actions, scores, witnesses and minute peaks against the originals before binding the local request hashes. Use an empty directory for the resulting audit.

```bash
study="$OUT/regrade46"
prior="$OUT/long45"
mkdir -p "$study/ten-minutes/mortar/0"
cp -R episodes "$study/"
cp -R ten-minutes/mortar/0/r46 "$study/ten-minutes/mortar/0/"
cp -R ten-minutes/mortar/1050 "$study/ten-minutes/mortar/"
for game in mortar throwm
do
    for role in r44 r45 r46
    do
        if [[ "$game" == mortar && "$role" == r46 ]]
        then
            continue
        fi
        "$PY" -I -B duration.py pack --fresh-prior "${common[@]}" "$study" "$prior" "$game" 0 "$role" || exit 1
    done
done
"$PY" -I -B duration.py summary --fresh-prior "${common[@]}" "$study" "$prior"
"$PY" -I -B duration.py check --fresh-prior "${common[@]}" "$study" "$prior"
```

### Record new games

Use a separate directory to run the browsers again. Each arm retains its first valid run and any failed attempts. The measured relay times and archive hashes belong to that run.

```bash
fresh="$OUT/record46"
for delay in 0 250 450 650 850
do
    "$PY" -I -B capture.py "${common[@]}" "$fresh" 60 "$delay" r46 || exit 1
    for game in mortar throwm
    do
        "$PY" -I -B live.py pack "${common[@]}" "$fresh" "$game" "$delay" || exit 1
    done
done
"$PY" -I -B live.py summary "${common[@]}" "$fresh"
"$PY" -I -B capture.py "${common[@]}" "$fresh" 600 0 r46
for role in r44 r45 r46
do
    "$PY" -I -B capture.py "${common[@]}" "$fresh" 600 1050 "$role" || exit 1
done
"$PY" -I -B duration.py pack --fresh-prior "${common[@]}" "$fresh" "$prior"
"$PY" -I -B duration.py check --fresh-prior "${common[@]}" "$fresh" "$prior"
```

### Repeat the sample comparison

Use the [returned control archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip) as `RETURNED`. The [sample verifier](../../unfamiliar-game-coverage/verify_stock.py) checks the archived build before comparing the four runs. Camera hashes require a matching renderer.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK46" "$OUT/starters46" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUT/starters46" "$R46" "$OUT/sample46.json"
```
