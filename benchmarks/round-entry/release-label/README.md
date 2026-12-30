# The game said “Release” twice

In PIZZAARROW, SDCP spent all 299 decisions looking at the title screen. The controls said “[Hold] Pull” and “[Release] Release”. My player took the second “Release” as a possible extra command. It decided it couldn’t trust the controls. A timer scored 511.

I fixed the way it reads that line and played the game again. **Revision 32 scored 1,474.** The rematch starts at 1 minute 28 seconds in the film. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-875c7ff3db4f3ca3) · [Download the video](../../../media/practice-demos/paired-controls/one-more-jump.mp4)

## One game, one seed

| Player | After 30 seconds | After 60 seconds |
|---|---:|---:|
| Last ranked player (#389) | 0 | 0 |
| Revision 30 | 0 | 0 |
| Revision 31 | 0 | 0 |
| Fixed timer | 459 | 511 |
| Revision 32, rematch | **822** | **1,474** |

The first four rows come from the [registered comparison](../paired-controls/transfer/games/pizzaarrow/result.json). I saw those results before testing this repair. The original comparison ended in four ties between revisions 30 and 31. [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8210324925) · [First attempts](../paired-controls/transfer/summary.json) · [Rematch and receipts](recordings/pizzaarrow/capture.json)

## What changed

On a declared single button, a release label followed by the word “release” can describe letting go. SDCP now accepts that form with a single clear hold, a start and a retry. The exception checks the button, action and number of commands. It rejects conditions, conflicting bindings and extra gestures. It works with other buttons and hold instructions. The player still waits for the input receipt, key release and movement before playing. [Patch](release.patch) · [Control tests](test_release.py)

- At 0.20 seconds revision 31 waited and revision 32 requested a 100 ms press. Both runs showed the same first eight pictures. The first different picture arrived at 0.50 seconds.
- At 7.30 seconds the timer and revision 32 had both reached 459. The timer kept tapping every 400 ms. On a later attempt SDCP tried holding for 400 ms every 800 ms.
- The rematch score rose from 904 to 1,474. The top left showed 1,474 at 31.25 and 31.30 seconds. The judge requires the same complete number in two consecutive pictures. [Original camera archives](../paired-controls/transfer/games/pizzaarrow/) · [Rematch pictures](recordings/pizzaarrow/pictures.tar.xz)

An earlier version also accepted an instruction to start after game over and treated Capslock as the hold action. I tightened both checks and played again. The two development runs produced the same 299 commands, 1,196 pictures and scores on this seed. The published recording is the run with both checks in place.

## Sixteen known games

I verified all **4,784 replies, 4,768 receipts and 19,136 pictures**. Revision 32 matched all 4,485 decisions on the other fifteen games. In AERIALBAR the player still tried only short taps. Its score stayed at zero. These are local practice results. [Comparison](comparison.json) · [Replay checker](compare.py)

The slowest reply in the recorded replay took 18.603 ms within the test’s 200 ms decision interval. The notebook rebuilt identically twice. I verified all 34 modules in a clean install and over the previous player. The installed suite passed 1,112 tests and the regression suite passed 230. Revision 31 passed the five control cases. Revision 32 passed all nine tests, including lost pictures, failed receipts, held input and episode reset. [Installed suite](tests.json) · [Regressions](regressions.json) · [Earlier control](control.json) · [Revision 32](release-tests.json)

The games and crisp-game-lib are by ABA Games. [Game selection](../one-key/README.md) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)

## Rebuild and replay

Use the [revision 31 build steps](../paired-controls/README.md#rebuild-revision-31) in the same shell with the original practice SDK. Keep `BUILD` pointing to revision 30, `CANDIDATE` to revision 31 and `R31` to its notebook. Start in this folder. The archive check restores the registered roles before comparing the new notebook with the earlier moves. It measures the new response times, checks both sets against the deadline and retains the reference times for byte comparison.

```sh
set -e
NEXT="$OUT/r32"
R32="$NEXT/sdcp-contest.ipynb"
ORIGINAL="../paired-controls/transfer"
python -I -B ../tap-response/build.py "$R31" "$SOURCE" "$KIT" ../.. "$NEXT" --base paired-controls --patch release.patch
python -I -B ../tap-response/build.py "$R31" "$SOURCE" "$KIT" ../.. "$OUT/r32-copy" --base paired-controls --patch release.patch
cmp "$R32" "$OUT/r32-copy/sdcp-contest.ipynb"
cmp build.json "$NEXT/build.json"
cmp imports.json "$NEXT/imports.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$NEXT" "$R31" > "$OUT/restore32.json"
cmp restore.json "$OUT/restore32.json"
python -I -B test_release.py "$CANDIDATE/modules" "$KIT" ../.. --control > "$OUT/control32.json"
cmp control.json "$OUT/control32.json"
python -I -B test_release.py "$NEXT/modules" "$KIT" ../.. > "$OUT/release32.json"
cmp release-tests.json "$OUT/release32.json"
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$ORIGINAL" recordings --reference comparison.json > "$OUT/checked32.json"
cmp comparison.json "$OUT/checked32.json"
```

To play a fresh minute, use the same practice browser and new working directories. The recorder checks the original archive before play. Each new capture has its own measured times and request hashes.

```sh
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$ORIGINAL" "$OUT/new32" --play "$OUT/camera32"
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$ORIGINAL" "$OUT/new32" > "$OUT/new32.json"
```
