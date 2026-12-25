# What happened between two identical pictures?

The road looked empty in the first and last pictures. A red car crossed it in between. The new SDCP watch recorded the first changed frame and the first frame where every selected pixel matched the original again. The car occupied the selection for **750 ms** by that measure. The same code checked a word in GNOME Text Editor. Its pixels differed for **774 ms** and then returned. [Watch both original recordings in 16 seconds](../../../media/practice-demos/selected-pixel-return/between-two-looks.mp4) · [Inspect the 152 receipts](results.json)

![The same empty road at the two endpoints, with a red car visible on the intermediate camera frame](comparison.png)

## What changed in the dashboard

The earlier selected-area watch ended at the first changed frame. An owner can now choose **When the original pixels return** for any visible selection up to 256 × 256 native pixels. The guest retains the original RGBA field and compares every later distinct revision with that field. A small update can undo one changed part while leaving another different. Comparing the full selection catches that case. The host checks the run, selected area, surface and ordering of the frames and times. The dashboard reports a return, a continuing difference, an unchanged interval or an interruption. [Guest, host, browser and regression-test changes](watch.patch)

The watch reports an optical event. It has no road detector, word list or task-specific model. No change to the normal telemetry stream is required. The owner explicitly requests the area, and the guest reads its pixels locally. The response contains no picture and makes no OCR call. The two-second interval still limits what it can observe. The independent camera supplied the pictures in the film.

## Measured on the original pictures

| Recorded source | Selections | Returned to original | Changed without an observed return | Stayed equal |
| --- | ---: | ---: | ---: | ---: |
| Mousepad and GNOME Text Editor | 8 | 8 | 0 | 0 |
| Frogger | 48 | 2 | 37 | 9 |
| Breakout | 48 | 0 | 5 | 43 |
| Four in a row | 48 | 0 | 0 | 48 |

All eight editor selections had identical pixels at their endpoints. The watch found the first departure and return in each one. The measured intervals ranged from **118 to 850 ms**. Their compact JSON responses were 220–222 bytes, excluding HTTP framing. On the three games, each full camera was partitioned into the same 8-column, 6-row grid before scoring. All 144 results matched an independent comparison of each complete area against its original pixels. On one road tile, pixels returned and later changed again before the last frame. [Inputs and acceptance conditions](https://github.com/lucronn/sdcp/issues/203) · [Original editor captures](../../../site/word-history/readings.json) · [Original game cameras](../../../site/camera-replay/)

This is a local replay of four recorded Linux editor sessions and three contest camera clips. It runs the production guest watch and host receipt parser with recorded pixels and a playback transport. The program assigns consecutive replay frame numbers to consecutive samples and preserves the recorded time differences. It maps the result back to the source frame IDs for the table and film. The shorter wall-clock timeout in playback terminates an exhausted recording. The independent camera covers up to two seconds per selection. A separate Chromium test exercised the dashboard format and checked that it issued no desktop input. Live VPS operation and network latency are unmeasured.

## Reproduce

To run the same guest watch and host reader on an area of an archived 20 Hz practice camera, pass the SDCP checkout, camera directory, inclusive frame interval and native rectangle. The adapter checks the original JPEGs and rejects gaps. In the mirrored Pong recording this command reports a change on frame 817 and a return on frame 836. [See the original pictures](../../unfamiliar-paddle/two-paddle-rally/at-wall/qualification/ball-crossing.png)

```sh
python practice_camera.py /path/to/sdcp /path/to/mirrored-inverted-trial --frames 801 841 --bounds 360 453 120 113
```

Run `python3 verify.py` in this directory with Pillow installed. It reconstructs every complete game image, checks it against the original decoded RGB digest and recomputes the 152 outcomes from the public pixels and recorded receipts. With a development checkout and its guest and host dependencies installed, run `python3 verify.py /path/to/sdcp` to exercise the production code again. The regression tests cover partial updates, loss of visibility, stale frames, skipped frames, a relay timeout and out-of-order replies. [Verifier](verify.py) · [Before and after source digests](sources.json) · [Film renderer](film.py)
