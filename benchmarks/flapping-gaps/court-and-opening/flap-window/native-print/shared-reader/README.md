# Read several labels from one stationary picture

A Linux practice notebook returned its frame-528 decision after the organizer had already rendered frame 532. The game had stopped moving. The notebook was trying several possible labels on the same picture. Each lookup repeated the grayscale conversion, blur, masks and search for connected letters. The prototype keeps those intermediate images for one decision. The word shapes, acceptance thresholds and action rules stay the same. [Original timing receipt](../first-native-attempt.json) · [Implementation](apply_reader.py)

On a Mac, the original Linux frame took **42.0 ms** of median decision CPU. Reusing its image processing reduced that to **15.2 ms**, across 21 alternating measurements. An active frame still took **1.5 ms**. The earlier Ubuntu restart picture remained readable and the controller still returned R. The eight probes included input from both operating systems and checked all 96 individual label readings. [Test conditions](protocol.md) · [Mac measurements and original camera digests](mac-timing.json)

## Fresh Linux and Mac results

On Ubuntu, median decision CPU for the stopped frame fell from **114.2 ms to 41.4 ms** (64%). The live notebook sent its frame-528 reply in **78.8 ms**. The organizer received it at frame **530**, two frames before the next decision. All 149 scheduled decisions arrived and the camera showed four gates passed. The slower predecessor had missed frame 532 on both earlier attempts. [Ubuntu timing samples](ubuntu-timing.json) · [Timed live camera and receipt](timed-game.json) · [Original missed decision](../first-native-attempt.json) · [Timing workflow](https://github.com/lucronn/sdcp/actions/runs/52017056077)

The final notebook scored **4 and 4** on the two live Ubuntu courses. It cleared at least three gates in one life on **13 of 13 Mac courses**. Across those Mac pairs, 1,937 of 1,937 controls and 7,748 of 7,748 pictures matched the immediate predecessor. In a separate 90-second run it passed **13 gates in one life** and reproduced all 1,796 pictures in the public replay. The complete comparison lists every missed decision in either version. [All Mac games](results.json) · [Ubuntu outcomes](linux-pairs.json) · [Native two-course run](https://github.com/lucronn/sdcp/actions/runs/52017264522) · [Watch the full flight](https://lucronn.github.io/sdcp/#replay-e16dc52e76df357b)

Both platforms passed **964 installed-source tests**. The working contest source passed **943 tests**. Kaggle ran the published notebook privately on an internet-disabled CPU and returned all 28 source cells and seven native helpers. On the organizer's four public games that download matched all 596 controls and pictures from the previous selection. The ordinary save produced the organizer's placeholder row. [Kaggle receipt](kaggle/hosted.json) · [Starter scores and all four comparisons](kaggle/selected-starters.json) · [Selection and verified download](selection.json)

## Reproduce the camera results

The new camera archive stores the organizer's fresh requests, receipts and score files. Pictures already in the previous release are referenced by their original JPEG hashes. Download the two archives, then run the following from this directory in the organizer practice environment. It unpacks both, reconstructs every request and independently rereads the score overlays. [Previous camera bundle](https://github.com/lucronn/sdcp/releases/download/native-flight-restart/native-print-cameras.tar.gz) · [Fresh records and Linux cameras](https://github.com/lucronn/sdcp/releases/tag/shared-flight-labels) · [Release hashes](archives.json)

```sh
python cameras.py recount native-print-cameras.tar.gz fresh-camera-records.tar.gz /path/to/kit
```
