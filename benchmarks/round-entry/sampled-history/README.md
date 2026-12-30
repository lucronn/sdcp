# Eight missed turns

I held one reply from each player for 1.65 seconds. The game kept counting. Revision 42 missed the first point and revision 43 got it. These are 12-second COUNT practice openings. [Original pictures and replies](late-skip.tar.xz) · [Checked result](opening.json)

![The counter shows one for a single diamond and two triangles. At 9.40 seconds the older player has an error and the new one has a point.](comparison.png)

## What happened

Both players chose to leave the inputs alone at 2.80 seconds. I delayed that reply in the local harness. Both lost the next eight decisions. When they got to look again at 4.60 seconds, the number was one. Revision 43 asked for a 100 ms tap. Space went down at 4.80 seconds. The score changed at 4.85 and the next picture confirmed it.

| Recorded event | Revision 42 | Revision 43 |
| --- | ---: | ---: |
| Measured delay including the injected wait | 1.658 s | 1.657 s |
| Request at 4.60 s | Skip | Tap Space |
| Points at 12 seconds | 0 | 1 |
| Decisions reproduced by a fresh server | 51/51 | 51/51 |

Both runs used the same seed, controls and viewport. Every delivered picture matched through the tap. The harness supplied 212 pictures per player, including eight from the gap. Each run had 50 following action receipts. The opening was familiar and the delay deliberate. [Capture and regrade](live_skip.py) · [Figure source](figure.py)

## Which pictures survived the delay?

The browser keeps recent pictures and discards some older ones to limit memory. The game then chooses up to eight pictures nearest to evenly spaced times. I had only accounted for the second step.

| At frame 92 | Earlier frame numbers |
| --- | --- |
| Expected from all pictures | 57, 61, **66**, **70**, 75, 79, **84**, 88 |
| Delivered from the browser | 57, 61, **65**, **69**, 75, 79, **83**, 88 |

Three pictures arrived one frame earlier than expected. That was enough for revision 42 to stop playing. Revision 43 checks the entire row of times against both schedules. A mix of the two still fails. [Notebook patch](sampled-history.patch)

I ran the kit's retention and sampling functions at all 450 four-frame intervals up to 90 seconds. This checks the clocks only. I then delayed one skip on recorded pictures in COUNT and DMISSILE. Each delay ended at the first press after launch. For each game I used 18 delays from zero to 3.4 seconds in 200 ms steps. I stopped at that decision.

| Test | Revision 42 | Revision 43 |
| --- | ---: | ---: |
| Accepted schedules with all earlier pictures available | 450/450 | 450/450 |
| Accepted schedules after browser retention | 8/450 | 450/450 |
| Correct presses with delays up to 1.4 s | 16/16 | 16/16 |
| Correct presses with delays from 1.6 to 3.4 s | 0/20 | 20/20 |
| Withheld presses on damaged packets | 14/14 | 14/14 |

Both players withheld an answer when the right number appeared only in history. Revision 43 also pressed when the reply landed at frame 60 and the opportunity came later. [Test code](sampling.py) · [Revision 42](sampling-parent.json) · [Revision 43](sampling-candidate.json)

## What happens over ten minutes?

I gave revision 42 a full ten minutes on the same DMISSILE seed and instructions used in [the previous rematch](../visual-cues/README.md). The first 1,196 pictures and 299 decisions matched. The player scored 19 points, asked for its last tap at 50.4 seconds and skipped the remaining **2,747 decisions**. At 66.85 seconds the start screen had returned. I had time to make coffee. [Full camera](ten-minutes.tar.xz) · [Timing and score](duration.json)

The final 10,660 pictures were identical. The harness reported zero missed turns, refusals, drops or player errors. The controls explain how to start the game, and the objective says the player can try again. The current player stops after the first round when it cannot identify a retry instruction. This cost nearly nine minutes on the title screen.

I sent all 2,999 recorded requests through a fresh revision 43 server. Every reply matched. That includes the nine minutes of waiting. These are practice points in one familiar game. Kaggle scores all 32 competition games and averages 16 on the public board. [Restore and replay](duration.py)

## Earlier checks

I repeated seven comparisons. All reports matched revision 42 after changing the notebook identifier. One player across 31 resets matched fresh instances on 9,568 fixed requests. The 317 double-delay tests include 315 full minutes and two comparisons ending at an earlier change of action. [Check the comparisons](parity.json) · [Reproduction script](parity.py) · [Earlier measurements](../visual-cues/README.md)

## Rebuild the notebook

Follow the [revision 42 build](../visual-cues/README.md#rebuild-the-notebook) through the comparison of `instructions-candidate.json`. Keep the shell open with the Python 3.12 practice environment, offline kit, source and cache, support directories, notebooks and benchmark checkout.

```sh
cd "$BENCH/round-entry/sampled-history"
R43="$OUT/r43/release"
BOOK43="$R43/sdcp-contest.ipynb"
PIN43=f2c8e31715dc7612a030220322a0fd9f4487e68828e0c8a86022cfb0fd523fcb
"$PY" -I -B qualify.py "$BOOK42" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" sampled-history.patch "$OUT/r43" "$OUT/checks43"
cmp build.json "$R43/build.json"
cmp imports.json "$R43/imports.json"
cmp "$BOOK43" "$OUT/r43/copy/sdcp-contest.ipynb"
cmp "$BOOK43" "$OUT/checks43/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks43/instructions-candidate.json"
```

All 25 commands passed. The standard build and two patch builds produced the same 763,165 bytes. The clean and stale installs each restored 34 modules. The checks covered 1,112 installed tests, 230 regressions, 13 restart checks, 77 road tests and the earlier instruction comparisons. [Qualification](checks/qualification.json) · [Command record](checks/commands.jsonl)

## Repeat the timing tests

```sh
"$PY" -I -B sampling.py "$BENCH" "$KIT" "$R42" "$PIN42" > "$OUT/parent43.json"
"$PY" -I -B sampling.py "$BENCH" "$KIT" "$R43" "$PIN43" > "$OUT/candidate43.json"
cmp sampling-parent.json "$OUT/parent43.json"
cmp sampling-candidate.json "$OUT/candidate43.json"
"$PY" -I -B parity.py "$BENCH" "$KIT" "$R43" "$PIN43" > "$OUT/parity43.json"
cmp parity.json "$OUT/parity43.json"
```

## Restore the cameras

```sh
opening() {
    mode=$1
    shift
    "$PY" -I -B live_skip.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" \
        "$BOOK42" "$BOOK43" "$PIN43" "$@"
}
opening check late-skip.tar.xz 50ebff1987d8359ad93d20a21145b7e03d5addce4d690bf12cf32bcb99d77186 > "$OUT/opening43.json"
cmp opening.json "$OUT/opening43.json"
"$PY" -I -B figure.py "$BENCH" late-skip.tar.xz "$OUT/comparison43.png"
"$PY" -I -B duration.py check "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK43" "$PIN43" \
    ten-minutes.tar.xz 4f09e36e5c95e5d09fb833869a7e0acfd546318d8e1dc69d175eb12f758eef12 > "$OUT/duration43.json"
cmp duration.json "$OUT/duration43.json"
```

To play the two openings again, choose an empty output directory. The observed delays depend on the machine.

```sh
NEW="$OUT/count43"
mkdir "$NEW"
opening record "$NEW" parent
opening record "$NEW" candidate
opening pack "$NEW" "$NEW/late-skip.tar.xz" > "$NEW/opening.json"
```
