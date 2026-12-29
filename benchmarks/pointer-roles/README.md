# The player can drag a ball. Can I ask it a different way?

I changed the way SDCP connects the thing to pick up with the place to drop it. For aiming, it carries the target noun into a phrase like “leave the green ones alone.” The reader also checks that the gesture used to start the game agrees with the controls. I tried every ordered pair of eight colors. [Patch](roles.patch) · [Tests](test_roles.py)

## The two games in the video

I used two introductions the previous player missed in [study #385](../number-instructions/README.md). Both players got the same pictures through the first changed action at frame four. The old player waited on the opening screens. The new one made **8 drops and 14 hits** in 30 seconds per game. The referee counted changes to the lights on the board. [Comparison](comparison.json) · [Video](../../media/practice-demos/pointer-roles/roles.mp4)

Across the four games I checked 596 decisions, 2,384 picture samples and 592 follow-up receipts. The final decision in each game has no subsequent packet. The locally rebuilt player repeated its 298 decisions exactly. [Replay](local-replay.json) · [Camera archive](cameras.tar.xz)

## A new writer

I froze the notebooks and the writer’s file before looking at the new instructions. The writer received the two original briefs and supplied ten equivalent and ten incompatible versions per game. Each equivalent case needs the exact tool and arguments for all 40 decisions. I stop on the first mismatch because the next recorded picture assumes the original action. The incompatible cases test the first decision only. [Registration](https://github.com/lucronn/sdcp/issues/386) · [Digests](registration.json) · [Writing](independent.json) · [Scoring](results.json)

| Check | #385 | First trial | Required |
| --- | ---: | ---: | ---: |
| Earlier pointer misses recovered | 0/4 | 4/4 | 3/4 |
| Fresh drag openings | 0/10 | 3/10 | 3/10 |
| Fresh aiming openings | 0/10 | 2/10 | 3/10 |
| Fresh openings together | 0/20 | 5/20 | 10/20 |
| Wait on incompatible starts | 20/20 | 20/20 | 20/20 |

All 15 misses were waits on the first decision. I kept #385 for practice. The next trial used this writing as development data. [First reading](first-reading.md) · [Selection](selection.json) · [Revision](../pointer-phrases/README.md)

## Earlier checks

Every earlier complete opening survived. The three previous sets of 32 openings went from 27, 18 and 14 matches to 27, 21 and 18. Both players acted on 28 of 72 conflicting instructions in the original layout and 2 of 72 in the swapped layout. Every response there was identical. [Conflict responses](trial-conflicts.json)

The rebuilt notebook passed 1,112 installed tests. All 596 starter controls and pictures matched. Two patch builds and the installed build produced the same notebook. The upload measured 952,302 bytes. [Tests](tests.json) · [Starters](stock-comparison.json) · [Upload](serialization.json) · [Aiming](targets.json) · [Clear shots](shots.json) · [Tile swaps](swaps.json)

## Reproduce

Run from this directory in the public checkout. The grade prints the complete result and exits 1 when the thresholds fail. The comparison below checks that the printed result matches this one.

```sh
out="$(mktemp -d)"
python -I -B ../pointer-roles/grade.py . > "$out/results.json" || test "$?" = 1
cmp results.json "$out/results.json"
```

For the replay I used Python 3.12.11, GGA 1.3, Pillow 13, NumPy 2.5.5, Polars 2.2.0, a native compiler and FFmpeg with libx264. Set `RUNS` to the organizer practice tree and `PARENT` to the folder with the [rebuilt #385 notebook](../number-instructions/README.md#reproduce).

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B build.py "$PARENT/sdcp-contest.ipynb" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
python -I -B test_roles.py "$out/trial" "$KIT"
book="$out/trial/sdcp-contest.ipynb"
python -I -B ../pointer-roles/pointer_audit.py .. "$KIT" "$book" "$out/response.json" --fresh independent.json
cp registration.json browser-freeze.json comparison.json "$out/"
tar -xf cameras.tar.xz -C "$out"
python -I -B ../pointer-roles/compare.py "$out" .. "$KIT" "$out/checked.json"
cmp comparison.json "$out/checked.json"
python -I -B ../pointer-roles/replay.py "$out" .. "$KIT" "$out/replay.json" --local
python -I -B ../pointer-roles/film.py "$out" .. ../../site/fonts "$out/roles.mp4"
```

Compare the actions, camera hashes and receipts. Timing and compiled helper hashes can vary.
