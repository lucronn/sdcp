# Waiting for a row I cleared

I cleared a row. SDCP spent **32.4 seconds** waiting for it to come back.

The next bar had already dropped one square. I had a picture from 50 milliseconds earlier, so I checked where the blocks landed and followed the bar down.

SDCP turned it on the first move. In three minutes it placed **34 pieces instead of 28** and cleared **12 rows instead of 9**. I tried four new boards. All four were ties.

[Play the comparison](https://lucronn.github.io/sdcp/#replay-2e95ff8c8aa3aed0) · [Download the video](../../../media/practice-demos/block-clear-entry/after-the-clear.mp4) · [Registered test](https://github.com/lucronn/sdcp/blob/5fa220ae291a4c2f9b4141a8aeab56e3fb164fe8/benchmarks/falling-blocks/cleared-entry/protocol.md) · [Five Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/52153028779) · [Issue 339](https://github.com/lucronn/sdcp/issues/339)

## The missing move

I first saw the stall on [board E](../first-shift/e-trial.tar.xz). To check the fix, I replayed the old pictures through both players. The selected player repeated all 3,596 replies on boards C, E, F and G. The trial matched all moves on C, F and G. On E it matched the first 662 replies, then sent Up at frame 2652. The remaining pictures still followed the original game. I played both versions again to find out where that turn would take them. [Selected replay](controls/original-selected.json) · [Trial replay](controls/original-trial.json)

| Time in the new game | What the cameras show |
| --- | --- |
| 2:12.45 | The bottom row disappears. A cyan bar appears at the top. |
| 2:12.55 | The bar is still at the top. Ten cells remain in the pile. |
| 2:12.60 | The bar drops one row. Both players have seen the same 2,652 pictures. The selected player waits and the trial sends Up. |
| 2:12.85 | The bar stands upright in the trial. |
| 2:16.65 | The next piece appears in the trial. |
| 2:43.20 | The next piece appears in the selected game, **26.55 seconds later**. |
| 2:45.00 | The selected player sends its first key after 162 waits. |

The game supplies four pictures per decision. The trial calculates where each remaining block should be after a completed row disappears. It checks those positions in the current picture and at most one earlier picture. To resume, it must see the same four connected cells at the top and then one or two squares lower. It checks the clock and the preceding input receipt before trusting the match. [Player change](cleared-entry.patch) · [Seven tests](test_cleared_entry.py)

## Ten three-minute games

I fixed the [boards and play order](protocol.json) before the run and kept the first recording of every game. E repeats the known failure. H through K are new. Each link opens the original recording archive.

| Board | Selected rows | Trial rows | Selected pieces | Trial pieces | First different move |
| --- | ---: | ---: | ---: | ---: | --- |
| E | [9](e-selected.tar.xz) | [12](e-trial.tar.xz) | 28 | 34 | Up at 132.60 s |
| H | [11](h-selected.tar.xz) | [11](h-trial.tar.xz) | 33 | 33 | None |
| I | [10](i-selected.tar.xz) | [10](i-trial.tar.xz) | 34 | 34 | None |
| J | [11](j-selected.tar.xz) | [11](j-trial.tar.xz) | 33 | 33 | None |
| K | [9](k-selected.tar.xz) | [9](k-trial.tar.xz) | 33 | 33 | None |

Both players cleared **41 rows on the four new boards**. Each pair matched every picture and every command. The new check triggered once across all five trial games, on E. All games ran to the time limit. The practice runner returned 0.0 for every game in its score field. I counted rows from the pictures, checking the lost cells against the shifted pile after each clear.

I checked 35,960 pictures, 8,990 replies and all 8,980 available receipts. Each receipt arrives with the next decision. There were zero input errors or timeouts. Both installed players reproduced every recorded command on their own games. [Results](results.json) · [Original run and hashes](run.json) · [Selected commands](controls/live-selected.json) · [Trial commands](controls/live-trial.json)

## Development build

The [practice release](https://github.com/lucronn/sdcp/releases/tag/cleared-entry) builds on the [five-tile maze reader](../../maze-reserves/terrain-window/README.md). The [selected notebook](../../maze-reserves/common-step/selection.json) and that parent shared the same falling-block code. The trial passed 1,088 installed tests. I also matched 24,700 decisions across the other games and all 897 moves on a second block layout. [Other games](regression.json) · [Second layout](../first-shift/archive.json)

I installed the fix in development. The only notebook cell that changed was `falling-blocks`. The development build passed 1,077 tests and repeated all 4,495 trial replies. I selected this release after [checking the copy Kaggle saved](qualification.md). [Development checks](development.json) · [Candidate identity](candidate.json)

## Mac practice check

The four 30-second starter games matched the saved contest player on all 596 decision pictures and all 596 commands. The displays showed 168 points in Off Line, 9 points in Blarglike, at least 29 seconds in Cavebots and $590 in Asteroid Capitalist for both players. The comparison used one complete four-game run with zero retries, action errors or timeouts. [Starter comparison](starters.json) · [Archive identity](mac-stock-archive.json)

Two earlier Mac runs hit a full disk while saving pictures. The runner retried Asteroid Capitalist in the first and failed to finish Off Line in the second. I kept both logs locally, reclaimed space and repeated the whole check. I also reran the local package and replay checks affected by the same storage problem. The ten Ubuntu games above all finished on the first attempt.

## Reproduce the comparison

Start in this directory in a full checkout. Use Python 3.12, the [organizer environment](../../../.github/workflows/practice-cleared-entry.yml) and FFmpeg. Set `WORK` to the absolute path of an empty directory. The [recording manifest](run.json) ties each archive to its first Ubuntu attempt. The score checker reads the original pictures, schedules and receipts, counts the lost cells and checks the resulting shifted pile for each clear. The player uses the last of the four pictures for each decision and one earlier picture if needed.

```sh
python -B results.py --check
python -B regression.py --verify controls > "$WORK/other-games.json"
diff -u regression.json "$WORK/other-games.json"
python -B starters.py "$WORK" --check
python -B film.py "$WORK/after-the-clear.mp4"
```

The commands below install the [selected build](../../maze-reserves/common-step/selection.json) and the [practice candidate](candidate.json), compile their helpers and send each recording through the installed participant. An archived trial replay can disagree with the old actions after its first correction. In a live replay the commands must match the record made by that player.

```sh
python -B - "$WORK" <<'PY'
from pathlib import Path
from runpy import run_path
import sys
from build_player import BENCH, HERE, SELECTED, read

root = Path(sys.argv[1])
stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
compile_helpers = run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"]
for role, pin in [("selected", SELECTED / "selection.json"), ("trial", HERE / "candidate.json")]:
    stage(root / role, notebook_release=read(pin))
    compile_helpers(root / role)
PY
KIT="$WORK/selected/kit"
for role in selected trial
do
    python -B replay_games.py "$WORK/$role/source" "$KIT" "$role" --archived > "$WORK/original-$role.json"
    diff -u "controls/original-$role.json" "$WORK/original-$role.json"
    python -B replay_games.py "$WORK/$role/source" "$KIT" "$role" > "$WORK/live-$role.json"
    diff -u "controls/live-$role.json" "$WORK/live-$role.json"
done
```

For the other games, use the [frozen camera archives and readers](../../maze-reserves/common-step/qualification.md#reproduce-the-checks) and the [input paths from the earlier study](../first-shift/README.md#replay-the-measurements). To run a fresh pair, follow the workflow with `python -B pair_games.py "$WORK/new-pair" e`.

```sh
BOOK="$WORK/trial/sdcp-contest.ipynb"
OUTPUT="$WORK/rechecked"
mkdir -p "$OUTPUT"
python -B ../../racing-health/visible-bottom/replay_release.py "$BOOK" "$RACING_READER" "$KIT" --trace-maze > "$OUTPUT/racing.json"
python -B ../../maze-reserves/nearby-exit/instructions.py "$BOOK" "$READER" "$KIT" "$INSTRUCTIONS" --package package.json > "$OUTPUT/instructions.json"
python -B regression.py --mixed "$BOOK" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER" > "$OUTPUT/mixed.json"
python -B regression.py --mazes "$WORK/trial/source" "$KIT" "$WORK/cache" > "$OUTPUT/mazes.json"
python -B regression.py --verify "$OUTPUT" > "$OUTPUT/verified.json"
diff -u regression.json "$OUTPUT/verified.json"
```
