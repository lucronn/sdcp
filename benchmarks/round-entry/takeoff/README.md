# Four frames after a late jump

At 30 seconds, the new player led all six delayed starts. Convenient time to end a demo. I ran another 30 seconds. [Watch the turn and the final scores](../../../media/practice-demos/takeoff/four-frames-late.mp4)

**I kept revision 48 as the local candidate.** Revision 49 won three of the four timings I had seen, with 2,961 points against 1,971. It lost both new timings, 977 to 1,254 in total. [Review the paired scoreboard pictures](scores.png)

| Added to one reply | 48 at 30 s | 49 at 30 s | 48 at 60 s | 49 at 60 s |
| --- | ---: | ---: | ---: | ---: |
| 250 ms | 457 | 480 | 462 | **1,234** |
| 450 ms | 192 | 479 | 503 | **752** |
| 650 ms | 192 | 454 | **503** | 460 |
| 850 ms | 192 | 504 | 503 | **515** |
| 1,050 ms, new | 192 | 456 | **503** | 462 |
| 1,250 ms, new | 477 | 502 | **751** | 515 |

In the video I slow down the 250 ms case. At 3 seconds, revision 49 asks for a tap. At 3.2 seconds the key goes down. At 3.3 seconds you can see the block change direction. Both players land on the same ledge. The next press sends them opposite ways. Revision 49 needs one tap to reach the next ledge and revision 48 needs two. [Video measurements](film.json) · [Render the replay](film.py)

At 1,250 ms, revision 49 led 502 to 477 at the halfway mark. Over the next 30 seconds it added just 13 points to its best. Revision 48 added 274. [Revision 48 scores](episodes/1250/parent.json) · [Revision 49 scores](episodes/1250/candidate.json)

## What changed

I started with a bad jump count. After a late reply, revision 48 could lose its sense of direction just before the block landed. It waited for a reversal before it checked for a landing. That meant the first jump from solid ground sometimes counted as a second jump in midair. In this game, that makes a big difference to the height the player expects to reach.

I moved the landing check earlier. The first two trials scored 503 each. That fixed the count, but the player still took off toward the wrong side of the screen.

The organizer sends four consecutive pictures at delivery. I now use them to measure the block’s speed if a press arrives late. All four must show the same airborne block moving steadily. Then I wait for the press to take effect. The next observation has to show a turn and a rise before SDCP starts steering. [Player patch](takeoff.patch)

The player treats the unknown number of earlier jumps as one until the next landing. When two paths would reach the same height at the same time, it favors the one that would send the next jump toward the center. It drops that preference when it sees the block settle on a platform.

I shuffled the middle pictures and tried again using four copies of the last one. Both changes preserved the final picture and the timestamps. Both stopped SDCP from deciding it knew which way the block was moving. A missing picture or refused press also stopped the correction. [Test cases](test_takeoff.py) · [First changed requests and adverse checks](takeoff.json)

## How I chose the player

The first three versions used the same development game. I tested the jump count alone at +250 and +450 ms, scoring 503 twice. The four-picture estimate scored 1,234 and 503 at those delays. Trying the direction preference on every jump scored 752 and 460 at +450 and +650 ms. It also changed a decision in the ordinary recording at 47 seconds. I restricted that preference to the period when lift was uncertain and froze the notebook. [Rules and development results](https://github.com/lucronn/sdcp/issues/399#issuecomment-8225937543)

I used JUJUMP with the same written instructions and seed 847875780 throughout. One reply at 2.2 seconds got the extra delay. Each player had a minute per delay. For ordinary play I kept the first minute and the full ten minutes. The original five revision 48 recordings were regraded with a fresh server. The two longer delays were new for both players. [Original recordings](../landing/episodes/) · [New recordings and reports](episodes/) · [Recorder and verifier](study.py)

I required a ten-minute best of at least 1,775, three wins and at least 2,366 points on the original four delays, and no decrease in the total on the two new delays. The checks also require clean inputs and exact replay. These points measure timing on one familiar practice game. Kaggle evaluates the player across 32 games.

## What replay confirmed

With ordinary timing, both players scored **1,234 at one minute** and **1,775 in ten minutes**. Their first different input request came 341.6 seconds in. The first different picture arrived 300 ms later. [All seven pairs](episodes/summary.json)

The first +450 ms trial for revision 49 also missed a second decision window at frame 332. I kept its record and repeated that trial. Both attempts had clean inputs. The other recordings passed the timing check on the first try. [Timing evidence](episodes/450/candidate.json)

Across 32 minutes of play, I checked 38,264 pictures and replayed all 9,544 decisions. Each recording ends before the last reply can appear in the next observation, leaving 9,530 receipts. Each score had to stay visible in two consecutive frames.

I also ran all seven revision 49 recordings through one player in succession, then repeated them with the key written as a button label. Both players matched every one of the 4,772 recorded replies. On each path the first takeoff after confirmed contact counted as jump one. [Results across games](sessions.json) · [How I checked the resets](sessions.py)

## Earlier games and build

Revision 49 matched all 596 control decisions and all 596 decision pictures on the four Kaggle samples. Its slowest sample reply took 69.642 ms. [Four samples](sample.json)

One instance matched fresh players on 9,568 prior observations across 32 practice games. The 315 pairs of delayed replies and 74 single delays also matched the prior checks. Earlier tests cover 2,970 aiming decisions, instruction wording, shot timing and edited platform pictures. [Game changes and delays](parity.json) · [Original practice games](original.json) · [Written controls](words.json) · [Aiming](aim.json) · [Release timing](flight.json) · [Prior cameras](prior-words.json) · [Geometry](geometry.json)

The two patch builds and the installed builder produced notebook SHA-256 `0c5300e9130a8237c0ae3e2d956b47c3d634ef4e85d541d849024e02b95676c2`. All 25 commands passed, including 1,112 installed tests, 230 regressions, 13 restart checks and 77 road checks. [Build manifest](build.json) · [Qualification](checks/qualification.json) · [Command results](checks/commands.jsonl)

## Reproduce the comparison

Continue in the Bash environment from the [revision 48 rebuild](../landing/README.md#reproduce-the-comparison). The previous benchmark provides the original ten-minute camera and the pinned organizer. The recorder requires the licensed practice cache. Use a fresh output directory. The notebook uses the existing offline packages.

```bash
cd "$BENCH/round-entry/takeoff"
OUTPUT="$OUT/takeoff"
R49="$OUTPUT/build/release"
BOOK49="$R49/sdcp-contest.ipynb"
PIN49=0c5300e9130a8237c0ae3e2d956b47c3d634ef4e85d541d849024e02b95676c2
mkdir -p "$OUTPUT"
"$PY" -I -B qualify.py "$BOOK48" "$SOURCE" "$KIT" "$BENCH" "$OUT/support/installed" \
    "$OUT/support/archive" takeoff.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R49/build.json"
cmp imports.json "$R49/imports.json"
cmp "$BOOK49" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK49" "$OUTPUT/checks/normal.ipynb"
player=("$BENCH" "$KIT" "$R49" "$PIN49")
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK47" "$BOOK48" "$BOOK49" "$PIN49")
"$PY" -I -B ../landing/test_landing.py "${player[@]}" > "$OUTPUT/geometry.json"
"$PY" -I -B ../named-controls/language.py "${player[@]}" > "$OUTPUT/words.json"
"$PY" -I -B ../release-aim/test_aim.py "${player[@]}" > "$OUTPUT/aim.json"
"$PY" -I -B ../release-aim/parity.py "${player[@]}" > "$OUTPUT/parity.json"
"$PY" -I -B ../flight-time/test_flight.py "${player[@]}" > "$OUTPUT/flight.json"
"$PY" -I -B ../named-controls/equivalence.py "${player[@]}" ../flight-time/episodes --prior > "$OUTPUT/prior-words.json"
"$PY" -I -B ../landing/regression.py "${player[@]}" ../named-controls/episodes --prior > "$OUTPUT/original.json"
"$PY" -I -B test_takeoff.py "${player[@]}" > "$OUTPUT/takeoff.json"
"$PY" -I -B sessions.py "${player[@]}" episodes > "$OUTPUT/sessions.json"
for file in geometry words aim parity flight prior-words original takeoff sessions
do
    cmp "$file.json" "$OUTPUT/$file.json" || exit 1
done
"$PY" -I -B study.py check "${common[@]}" .
"$PY" -I -B film.py "$BENCH" episodes "$OUTPUT/four-frames-late.mp4" > "$OUTPUT/film.json"
```

### Record new attempts

Use a fresh directory. The organizer restores the five existing revision 48 recordings, then verifies the original notebook on each request. It runs both notebooks live on the two additional delays. Timing and rendering can vary on a new machine.

```bash
for delay in 0 250 450 650 850 1050 1250
do
    for role in parent candidate
    do
        if [[ $role == candidate || $delay -ge 1050 ]]
        then
            "$PY" -I -B study.py record "${common[@]}" "$OUTPUT" "$delay" "$role" || exit 1
        fi
        "$PY" -I -B study.py pack "${common[@]}" "$OUTPUT" "$delay" "$role" || exit 1
    done
done
"$PY" -I -B study.py summary "${common[@]}" "$OUTPUT"
"$PY" -I -B study.py check "${common[@]}" "$OUTPUT"
"$PY" -I -B sessions.py "${player[@]}" "$OUTPUT/episodes"
```

### Four Kaggle samples

Use the same [returned reference archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip) as `RETURNED` and a matching renderer.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK49" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R49" "$OUTPUT/sample.json"
```
