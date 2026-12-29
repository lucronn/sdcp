# Same games, different writer

I got **20/20** when I went back to the examples I had used to change the player. A different writer tried it. I got **2/20**.

I revised how the player assigns roles when a sentence names the destination first or describes the target while it’s moving. The new version kept all 225 previously successful openings and all 20 earlier incompatible waits. I registered it against the same reference player and cutoffs before reading the second writer's file. [First result](../pointer-roles/first-reading.md) · [Revision plan](https://github.com/lucronn/sdcp/issues/386#issuecomment-8173049630) · [Patch](roles.patch) · [Retention check](retention.json)

## The second writer

Each match requires 40 consecutive decisions with the same tool and arguments. Both trial builds matched the same two aiming openings and zero drag openings. All 18 revision misses began with a wait at frame four. The first trial's result on this second set is a follow-up measurement. [New writing](independent.json) · [Original cutoffs](../pointer-roles/protocol.md) · [Registered score](results.json) · [First trial on the second set](first-current.json)

| Input on the same 20 cases | Drag | Aim | Full matches |
| --- | ---: | ---: | ---: |
| Selected #385 | 0/10 | 0/10 | 0/20 |
| First trial | 0/10 | 2/10 | 2/20 |
| Revision | 0/10 | 2/10 | 2/20 |
| Revision with original controls | 1/10 | 3/10 | 4/20 |
| Revision with original goal | 5/10 | 9/10 | 14/20 |

I changed one field at a time after grading. Restoring the original goal recovered twelve openings. Restoring the original controls recovered two different ones. Four still failed both checks. Those four all involved dragging. [Controls restored](trial-restored-controls.json) · [Goal restored](trial-restored-description.json)

The player also pressed Space during a countdown even though starting early would disqualify it. It saw an explanation of what Space does and treated it as permission to start. That left 19/20 correct waits. The earlier trial waited on all 20. I kept #385 for practice. [First decisions](trial-pointer.json) · [Selection](selection.json)

## Browser play

I repeated the two 30-second games from the first trial with the same settings and earlier instructions. The selected player stayed on both opening screens. The revision made **8 drops and 14 hits**. The footage shows the earlier instructions. The final chart shows what happened with the second writer. [Video](../../media/practice-demos/pointer-phrases/phrases.mp4) · [Paired outcomes](comparison.json)

One initial aiming response took 275 ms and frame 216 was missing. I kept that record and reran both sides sequentially with the frozen players and settings. Each of the four complete games has 149 decisions. I verified 2,384 picture samples and 592 follow-up receipts. The local revision repeated all 298 decisions. [Timing and initial digests](timing-check.json) · [Local replay](local-replay.json) · [Camera archive](cameras.tar.xz)

## Other checks

The initial 168-window aiming test had one late reply. A repeat had six. In the 1,008-window hazard test, 19 replies reached the 200 ms deadline, including six clicks. The referee credited 997 hits. No forbidden target was hit. The timing checks failed. These measurements overlapped other local jobs. [First run](shots.json) · [Repeat](shots-repeat.json) · [Hazard test](targets.json)

All 1,112 installed tests passed. The installed build and two patch builds produced identical notebooks. The four organizer starters matched all 596 controls and all 596 pictures. The serialized upload measured 954,351 bytes. [Tests](tests.json) · [Starters](stock-comparison.json) · [Size](serialization.json)

## Reproduce

Run from this directory in the public checkout. The grade prints the complete result and exits 1 when the thresholds fail. The comparison below checks that the printed result matches this one.

```sh
out="$(mktemp -d)"
python -I -B ../pointer-roles/grade.py . > "$out/results.json" || test "$?" = 1
cmp results.json "$out/results.json"
python -I -B retention.py ../pointer-roles . > "$out/retention.json"
cmp retention.json "$out/retention.json"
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
cp results.json trial-pointer.json trial-restored-controls.json trial-restored-description.json "$out/"
python -I -B ../pointer-roles/film.py "$out" .. ../../site/fonts "$out/phrases.mp4" --wording
```

Compare the actions, camera hashes and receipts. Timing and compiled helper hashes can vary.
