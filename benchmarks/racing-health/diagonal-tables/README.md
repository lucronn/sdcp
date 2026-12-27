# The first racing reply

The median first reply in public Off Line practice fell from **8.95 to 6.63 ms on Mac** and **9.51 to 6.81 ms on Ubuntu**. Median CPU time on the decision thread fell 59% on Mac and 40% on Ubuntu. Launch plus the first reply cost 161 ms more on Mac and 41 ms more on Ubuntu. Both fit the registered allowance of 10% plus 100 ms. The scores tied.

The baseline is the [selected racing notebook](../visible-bottom/selection.json). Each experiment starts four fresh processes per version per host. Each row compares medians within one experiment on one host. The reply clock runs from the start of request preparation to the returned action. CPU time measures the decision thread. Launch includes interpreter startup, notebook setup and binding the readers through listener readiness, plus the first reply. I calculate that sum for each process before taking its median. The SDK loads the game separately in about 16 seconds. Times in the table are in milliseconds.

| Change | Host | Reply before → after | CPU before → after | Launch and reply before → after | Passed on host |
| --- | --- | ---: | ---: | ---: | --- |
| Tables | Mac | 10.13 → 11.11 | 5.56 → 4.81 | 1626.8 → 1703.6 | No |
| Tables | Ubuntu | 12.72 → 9.06 | 7.15 → 5.05 | 2374.8 → 2403.6 | Yes |
| Tables and readers | Mac | 8.95 → 6.63 | 5.08 → 2.08 | 1424.8 → 1585.9 | Yes |
| Tables and readers | Ubuntu | 9.51 → 6.81 | 5.54 → 3.34 | 1970.0 → 2011.1 | Yes |

## What ran

1. **Compute each color difference once.** Three tables of 256 × 256 bytes tell the driver which colors could be the car, road stripe or hazard. Each pair of channels has only 511 possible signed differences. I computed the flags for those differences once, used overlapping windows to fill the rows and applied two brightness checks. Every byte matched. On the first Mac set the median build took 0.136 ms of CPU, down from 1.529 ms. The first round trip rose on the Mac, so this version failed its timing test. [Change](tables.patch) · [Registration](https://github.com/lucronn/sdcp/issues/22#issuecomment-8116040904) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/52082501929) · [Results](results.json)
2. **Load the reader functions at startup.** I kept the same table change and moved three library lookups into the constructor. They decode JPEG rows, classify colors and read color planes. A missing reader can retry on demand. The player still waits for an actual picture to build its tables. This test compares the combined change with fresh runs of the original player. [Change](prepared/readers.patch) · [Registration](https://github.com/lucronn/sdcp/issues/22#issuecomment-8116129038) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/52083042722) · [Results](prepared/results.json)

The first experiment matched all 232 pairs of pictures and actions. In the second the new driver answered 232 requests. The original answered 231. Every shared picture and move matched. All 32 starts scored 32 points. In the second experiment the organizer received each opening Space reply at frame 5 and applied it at frame 8.

On the Mac the original player missed frame 104 in one reverse-order run. It decided to skip in 1.269 ms at frame 100. The return from the callback took another 139.398 ms. The SDK received the reply at frame 104 and applied it at frame 108. This gap occurred later in the game and at a different stage of the reply from the Ubuntu opening below. [Look for `gaps` in the Mac starts](prepared/results.json)

Both trial versions passed all four Ubuntu practice games. Each returned 596 of 596 commands, matching the original pictures, moves and practice scores. Off Line scored 168 points. Blarglike scored 9. The longest observed Cavebots battle lasted 29 seconds, and Asteroid Capitalist earned $570. A separate minute of Cavebots delivered 299 of 299 replies in each experiment. The controls recorded zero input timeouts, refusals or drops.

The first installed package passed 1,018 tests and the second passed 1,021. The second package also replayed all 15,442 recorded requests from five races and three other games with identical actions. I applied the two changes and their five regression tests to the development player, then ran all 1,003 local tests in a staging copy and in the checkout. The development tree contains other changes, so its notebook has a different digest. The benchmark timings apply to the pinned trial. The contest download still points to the previously selected racing notebook. [Request and action digests](prepared/replay.json) · [Development tests](prepared/development.json) · [Trial identity](prepared/package.json) · [Contest selection](../visible-bottom/selection.json)

## Reading the receipt

I originally labeled the number of frames simulated on arrival as the execution frame. The organizer reports three fields. `run_frame` counts frames simulated when the reply arrives. `received_frame` includes the organizer’s wall-clock adjustment. The next decision grid point after receipt, `frame`, is when the command takes effect. The picture at that point still shows the scene before the input. The reports now retain all three fields. [Pinned organizer files](../../submission-output/public-roster/hosted-linux/inputs.json)

## Why I checked the first reply

One [earlier Ubuntu game](../visible-bottom/gap-clocks.json) missed two turns while the player was deciding to press Space. The callback took 423.005 ms and its thread used 10.964 ms of CPU. The source of the other 412.041 ms remains open. In the first experiment one original player took 90.41 ms to reply. Its callback ran for 86.66 ms with 6.79 ms on the decision thread. The reply arrived at frame 6 and Space took effect at frame 8. I retained this start in the comparison. Four starts per role measure the typical first reply in this sample. Rare delays need a longer observation window. [Original clock and correction](../visible-bottom/README.md#three-ubuntu-runs) · [Live check of the reporting change](https://github.com/lucronn/sdcp/actions/runs/52082543201) · [Investigation](https://github.com/lucronn/sdcp/issues/22)

## Reproduce the checks

Use Python 3.12 with the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Run the commands from this directory of a full checkout. Both [archives](https://github.com/lucronn/sdcp/releases/tag/racing-channel-differences) include 16 timed starts and two control runs. Each contains the player and gateway clocks for the timed decisions, actions, picture hashes, score evidence, server startup metadata and test summaries. The verifier checks the archive identities, original game and output records, the time intervals and every available receipt. A final command has no following observation. [First checksums](archives.json) · [Second checksums](prepared/archives.json)

```sh
gh release download racing-channel-differences -R lucronn/sdcp -p practice-clocks.zip -p prepared-clocks.zip
gh release download visible-racing-bottom -R lucronn/sdcp -p first-ubuntu-entry.zip
python3 -B verify.py practice-clocks.zip first-ubuntu-entry.zip > first.json
cmp results.json first.json
python3 -B verify.py prepared-clocks.zip first-ubuntu-entry.zip --prepared > second.json
cmp prepared/results.json second.json
```

To repeat the experiment, set `KIT` to the [public kit](../../submission-output/public-roster/hosted-linux/inputs.json) and download the [original source](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/practice-source.tar.gz). The builder runs the complete installed suite for each version. The playback command downloads the original notebook, builds the trial and checks their identities in a fresh directory. Use `forward`, `reverse`, `circuit` and `minute` in separate directories. Omit `--prepared` for the first experiment. [Original protocol](protocol.md) · [Second protocol](prepared/protocol.md) · [Workflow](../../../.github/workflows/racing-channel-differences.yml)

```sh
python3 -B build.py practice-source.tar.gz "$KIT" trial --prepared
python3 -Bu play.py fresh-start forward --prepared
python3 -B compare_tables.py fresh-start/selected/source fresh-start/trial/installed --prepared
```

For the separate replay, use the [original qualification reader](../stripe-followup/finish.md#reproduce-the-check) as `READER` and the same public kit. The playback script checks the original organizer request bytes, runs a fresh participant per recording and compares every returned command and combined digest. The public downloads contain five race recordings and three other games.

```sh
python3 -B ../visible-bottom/replay_release.py trial/sdcp-contest.ipynb "$READER" "$KIT" > replay-check.json
cmp prepared/replay.json replay-check.json
```
