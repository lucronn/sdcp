# What does 32 out of 48 buy on Kaggle?

My first notebook got **3/48** on six practice games. The second got **32/48**. Kaggle gave me **0.164** and **0.161**, respectively. A very efficient way to lose three thousandths. [First run](../independent-circuit/results.json) · [Second run](../first-moves/known/results.json) · [Public scores](../first-moves/leaderboard.json)

I built a scorer that uses the organizer's reference values and gives every game one sixteenth of its split. The four downloadable games appear on the public leaderboard alongside twelve undisclosed games. All sixteen private games are undisclosed. A local score is exact only for a complete set of supplied results.

## December 31 score check

Revision 50 scored **0.165** on Kaggle. My forecast was **0.1625**, low by 0.0025. At 05:45 UTC the public board showed 2,708th of 4,094. The leader had 0.598. [Submission receipt](../round-entry/visible-turns/submission-r50.json) · [Completed score and rank](leaderboard-r50.json) · [Original forecast](r50.json)

The two forecasts made using only earlier scores missed by 0.003 and 0.0025. Across the three entries, the four 30-second counters stayed the same. That leaves the three-score average, **0.1633**, as my low-confidence estimate for revision 68. I have no measurements from the twelve other public games. [Recalculate with three results](through-r50.json) · [Revision 68 report](r68-after-r50.json)

Run these from this directory with Python 3.12 or newer. The scorer excludes an entry's own result and every later result. The first command reproduces the forecast I made before the third submission.

```bash
python3 -I -B score.py estimate ../round-entry/monochrome/sample.json --history through-r50.json | cmp - r50.json
python3 -I -B score.py estimate ../round-entry/known-grid/sample.json --history through-r50.json | cmp - r68-after-r50.json
```

## Before the third submission

The two ranked builds and the latest challenger gave the same readings after 30 seconds. These are practice measurements from the screen. The local gateway supplied nulls and placeholder zeroes.

| Game | Observed | Reference | Normalized |
| --- | ---: | ---: | ---: |
| Off Line | 168 points | 781 | 0.2151 |
| Blarglike | 9 points | 902 with a floor of 1 | 0.0089 |
| Cavebots | At least 29 seconds | 600 | ≥0.0483 |
| Asteroid Capitalist | $590 | $5,760 | 0.1024 |

The four readings average 0.0937. Their observed contribution at public weight is 0.0234 after just 5% of the allotted time. The only available chronological check used the first result to predict the second. It predicted 0.164 and missed by 0.003. A single miss cannot give a reliable error range.

My initial public estimate was **0.1625**, the mean of both submissions. Confidence is low. The two matched openings offer no measured reason to move it. [Revision 50](r50.json) · [Revision 52](r52.json)

## What happened after ten minutes

I ran the December 29 ranked notebook and revision 52 on the same dates and seeds. All **11,996** decision pictures matched, as did every requested tool and parameter. There were no input timeouts in the eight accepted episodes. The first race and cave runs of the ranked notebook each missed one decision window. I retained those receipts, excluded both attempts and repeated those two games. [Ranked measurements](ranked.json) · [Challenger measurements](challenger.json) · [Frame counts and evidence digests](receipts.json)

| Game | Both notebooks | Normalized |
| --- | ---: | ---: |
| Off Line | 3,534 points | 1.0000 |
| Blarglike | 221 points | 0.2442 |
| Cavebots | At least 599 seconds | ≥0.9983 |
| Asteroid Capitalist, highest balance | $3,100 | 0.5382 |
| Asteroid Capitalist, total earned across restarts | $10,910 | 1.0000 |

Using the highest balance gives the four games a combined weight of **0.1738** on a 16-game board. Counting all earnings gives **0.2027**. The ranked entry scored **0.161** across the whole public split. The remaining twelve games would have to contribute a negative score. Both interpretations fail the consistency check, so the full-run adjustment is withheld. The local conditions and visible counters cannot reproduce Kaggle's per-game readings from this aggregate alone. [Full calculation](ten-minutes.json)

## Score another build

Use Python 3.12 or newer from this directory. These commands use the saved public measurements. A sibling checkout of sdcp-progress also works when running the command in sdcp/experiments/kaggle_scoring. Set `--benchmarks PATH` before the subcommand to use a different checkout.

```bash
python3 -I -B score.py estimate ../round-entry/monochrome/sample.json
python3 -I -B score.py estimate ../round-entry/opening-timing/sample.json
```

Supply the new paired sample report from [verify_stock.py](../unfamiliar-game-coverage/verify_stock.py). The check uses the four public game IDs, 149 replies and 148 follow-up receipts per game, the fixed December 23 practice clock and matching seeds. A changed score can be useful even when it breaks exact playback parity.

For raw practice records, run `python3 -I -B score.py measure /path/to/practice.json` on the four-game circuit or give it the four individual practice files in one invocation. Save the JSON and use it as the estimate input for a 30-second run. Use `--full RANKED.json CANDIDATE.json` for a matched pair of ten-minute records. The input needs the recorded visible comparisons from the [practice scorecard](../practice-score-references/README.md). A refused, dropped, wall-capped or incomplete series fails the check.

## What changes the estimate

I start with earlier **submission** scores. The team row shows the best score so far. I match each notebook digest to the local evidence and check the [hosted copy](../falling-blocks/bar-redraw/hosted.json) when Kaggle returned different notebook bytes. For a previous submission the estimator cuts the history off before that entry.

For each earlier build I subtract its normalized practice readings from the new ones and divide each change by 16. The method excludes games with only a minimum reading on either side. Adding those changes to the earlier public score gives a scenario where the observed gains last and everything else stays equal. An impossible remainder suppresses that scenario. All other public games together can contribute at most 12/16.

To calibrate how much of that scenario to use, I replay the submissions in time order. At each step I predict with the preceding scores alone. The weight minimizes squared prediction error between the historical mean and the adjusted scenario, using only previous forecast errors. It ranges from zero to one. With identical openings the data cannot identify a weight. The command reports `null` and uses the public mean. The report includes the standalone errors for both methods so a new score can show whether the adjustment helped.

For new estimates, use `--history through-r50.json`. Published examples that omit this option use the [first two entries](history.json) to reproduce earlier forecasts. After Kaggle scores another notebook, extend the [three-entry history](through-r50.json) with its submission ID, public snapshot, release record and local comparison paths. Paths are relative to the benchmarks folder. Use the release snapshot taken when this submission was the newest entry. Retain earlier snapshots. Rerun the command for the next candidate. [Submission results](../first-moves/leaderboard.json) · [Matched openings](../first-moves/stock-comparison.json)

## Calculate a complete split

`python3 -I -B score.py score results.json` accepts an array of 16 or 32 unique game rows. Each has a `game_id` and a `split` of `public` or `private`. Supply one of these forms per row.

```json
{"game_id":"blarglike","split":"public","value":9,"rule":{"floor":1,"reference":902}}
```

```json
{"game_id":"example","split":"private","normalized_score":0.75}
```

```json
{"game_id":"unplayed","split":"private","status":"skipped"}
```

For a scored gateway export use `python3 -I -B score.py score gga_run_details.json --membership splits.json` with a JSON object mapping every game ID to its split. Each supplied split gets its own unweighted mean. Skips count as zero. Missing games, repeated IDs, contradictory scores and the null practice placeholders raise errors.

For higher-is-better metrics the floor is the larger supplied floor or idle score, defaulting to zero. Divide progress above the floor by the distance from floor to human reference. With `"direction":"minimize"` divide the reference by the positive reading. A nonpositive reading scores zero. The raw result is capped to the interval from zero to one. A gateway result is already normalized. [Reference rules and kit hashes](../practice-score-references/organizer.json)

## Verification

I rechecked the eight accepted ten-minute games against their installed files and native delivery logs. All 23,992 decisions and 23,984 follow-up receipts passed. The same check caught missed windows in a later maze experiment, including one run that displayed the identical 221-point peak. [Run the delivery audit](../maze-return-stairs/README.md#check-future-calibration-panels) · [See the excluded runs](../maze-return-stairs/selection.json)

Run the checks with the extracted competition kit. The suite compares 42 readings and the split mean against the organizer's Python implementation. A practice file may belong to only one notebook and game duration. The scorer recognizes the verified hosted copy of the first release. It rejects conflicting practice hashes before it chooses the earlier submissions for a forecast. A survival reading must also fit the recorded time window. It also tests exclusion of future scores, the fitted weight on changing scores, rejected inputs, missing data and inconsistent totals.

```bash
GGA_KIT="$KIT" python3 -B -m unittest -v test_splits test_score
```

## Repeat the ten-minute measurement

Use the recorder and kit from the [revision 52 environment](../round-entry/opening-timing/README.md#reproduce-the-comparison). Set `BOOK389` to the [earlier ranked release](../first-moves/README.md), `BOOK52` to the rebuilt challenger and `OUT` to a fresh output directory. I used the Mac headless launcher and started a new notebook process for each sample. These are individual practice episodes. Kaggle runs a single instance through the roster.

```bash
cd "$BENCH/public-calibration"
mkdir -p "$OUT"
for player in ranked challenger
do
    book="$BOOK389"
    if [[ "$player" == challenger ]]
    then
        book="$BOOK52"
    fi
    records=()
    for game in off_line blarglike cavebots asteroid_capitalist
    do
        dest="$OUT/$player-$game"
        /usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0 "$PY" -B "$SOURCE/practice_notebook.py" \
            "$book" "$dest" --official "$KIT" --game "$game" --minutes 10 \
            --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
            --reuse-tool-catalog --hash-frames || exit 1
        records+=("$dest/practice.json")
    done
    "$PY" -I -B score.py measure "${records[@]}" > "$OUT/$player.json" || exit 1
done
"$PY" -I -B score.py estimate ../round-entry/opening-timing/sample.json \
    --full "$OUT/ranked.json" "$OUT/challenger.json" > "$OUT/ten-minutes.json"
```

For a replay of the published calculation with the original digests, use the two saved measurements.

```bash
python3 -I -B score.py estimate ../round-entry/opening-timing/sample.json \
    --full ranked.json challenger.json | cmp - ten-minutes.json
```
