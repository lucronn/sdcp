# Remembering an empty staircase

The selected notebook spent its last battery point stepping upstairs. It earned 42 points and immediately needed to restart. The revised notebook used the two pictures after that move to measure nine steps to the closest charger. The next time it entered floor six, it arrived with **nine battery points**. The selected notebook arrived with **zero** again. Over four minutes their best pictured scores were **42 and 72**. [Watch the original game pictures](https://lucronn.github.io/sdcp/#replay-9bbbb2ff64e99369) · [Trial notebook and cameras](https://github.com/lucronn/sdcp/releases/tag/maze-last-charge-crossing)

Both players made the same first 617 decisions. At 123.6 seconds, on identical floor-two pictures, the selected notebook went down and the trial went right. The selected notebook replayed on the trial’s camera also chose down. On that third attempt they reached floor six at 155.4 and 151.0 seconds with the same six nutrients. Their peak scores for that attempt were 36 and 48. On attempt four the trial reached floor eight with nine nutrients for 72 points. [Attempts, first different move and score pictures](results.json)

## What the notebook learned

The game acknowledged a step onto the adjacent staircase with one battery left. The next floor appeared with zero battery, unchanged nutrients and the expected higher score. The revised notebook remembers the failure against the room it just left. It can strengthen the exit target when two consecutive pictures agree about the new room. Here, either interpretation of two changing squares gave the same distances to the stationary batteries, at 9, 12 and 15 moves. This target measures access to a charger. Moving flowers can also affect how a run plays out. [Planner patch](planner.patch) · [Independent route measurement](pictured-stations.json) · [Six regression cases](test_terminal_stairs.py)

On the original two-minute camera, both notebooks reproduced all 599 replies. When they returned to floor two at 118.0 seconds, the selected notebook recalled a target of 15 and the trial recalled 27. Neither changed a move before that short clock ended. In a separate replay of the longer trial camera I kept only the one-point requirement and disabled the stronger distance calculation. That version still turned right at 123.6. At 148.6 seconds it went down where the full trial went right. The replay isolates the changed decision on the same pictures. It supplies no alternative final score. [Selected memory](original-released.json) · [Revised memory](original-trial.json) · [One-point replay](one-point-replay.json)

## First Ubuntu games

| Practice board | Selected peak | Trial peak | Game seconds, selected / trial |
| --- | ---: | ---: | --- |
| October 18, original failure | 42 | 72 | 240 / 240 |
| November 12, fresh | 154 | 154 | 176.2 / 174.45 |
| November 13, fresh | 640 | 640 | 166.6 / 168.35 |

The October games answered and reproduced all 1,199 decisions each. The four November runs hit the organizer’s default 480-second wall allowance. Every overlapping picture and input on those first November runs matched across notebooks, 871 on November 12 and 832 on November 13. All six cameras and the original organizer records are in the release. The first games missed the six-complete-clocks requirement. I kept those four first runs and registered the same two November dates again with more wall time. [Registration](registration.md) · [First jobs](https://github.com/lucronn/sdcp/actions/runs/51925645500) · [Supplemental conditions](fresh-clocks.md) · [Supplemental jobs](https://github.com/lucronn/sdcp/actions/runs/51927690441)

All 923 installed tests passed on Mac and Ubuntu. On the standard four-game circuit, all 596 inputs and pictures matched the selected notebook on Mac, and all 596 matched on Ubuntu. Both offline save layouts passed. The trial is experimental. [Ubuntu suite](ubuntu-tests.txt) · [Mac circuit](mac-stock.json) · [Ubuntu circuit and saves](ubuntu-stock.json) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/whole-line-fifteen) · [Issue 259](https://github.com/lucronn/sdcp/issues/259)

## Complete November clocks

With the organizer’s wall allowance increased from 480 to 900 seconds, both notebooks completed all 240 game seconds on both fresh layouts. They tied at **154 on November 12** and **1,392 on November 13**. All 1,199 pictures and inputs matched between notebooks on each board. Every picture and input from each shortened first run also matched its longer counterpart through the original stop. Neither fresh maze produced an empty staircase crossing. The October improvement and these two fresh ties are practice results. The original six-complete-clocks condition remains unmet. [Extended comparison](extended/results.json) · [Original game files and sizes](extended/archives.json) · [Native run receipts](extended/native-runs.json)

## Reproduce the comparison

From this directory, use the organizer practice environment listed in the Ubuntu workflow. The staging command downloads both public notebooks, verifies the 102 organizer files, rebuilds each notebook and compiles its native helpers. Choose new build, asset and record directories.

```sh
qual=../../maze-flower-approach/shared-arrow/pictured-landings/qualification
python "$qual/native.py" stage "$BUILDS" diagnostic parent --study study.json
python "$qual/native.py" stage "$BUILDS" diagnostic trial --study study.json
gh release download maze-last-charge-crossing -R lucronn/sdcp -p 'ubuntu-diagnostic-*' -p 'ubuntu-fresh*' -p 'ubuntu-stock.tar.gz' -D "$ASSETS"
python "$qual/../missed-approach/restore.py" "$ASSETS" "$RECORDS" --study .
python outcomes.py "$RECORDS" "$BUILDS/packages/parent" "$BUILDS/packages/trial" \
  "$BUILDS/packages/trial/kit" measured.json
cmp results.json measured.json
gh release download maze-last-charge-crossing -R lucronn/sdcp -p 'ubuntu-extended*' -D "$LONG_ASSETS"
python "$qual/../missed-approach/restore.py" "$LONG_ASSETS" "$LONG_RECORDS" --study extended
python extended/compare.py "$RECORDS" "$LONG_RECORDS" "$BUILDS/packages/parent" \
  "$BUILDS/packages/trial" "$BUILDS/packages/trial/kit" extended-measured.json
cmp extended/results.json extended-measured.json
```

To check the original two-minute example, extract `ubuntu-oct18-practice-records.tar.gz` from the earlier native qualification release, put its `ubuntu-oct18-parent-decisions.zst` in the extracted `parent` folder as `decisions.zst`, and pass that folder to `floor_six.py` with the trial package, organizer kit and an output file. Use `memory.py --retries` to reproduce the historical memory files. Its fourth argument is an output file. Its first three are the camera folder, staged notebook package and organizer kit. [Earlier original camera files](https://github.com/lucronn/sdcp/releases/tag/maze-native-qualification) · [File sizes and checksums for the six four-minute runs](archives.json)
