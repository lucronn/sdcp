# Should the racer hug the center?

Off Line awards points while the car sits on the green stripe. In an earlier recording the stripe stayed green when the center of the car was 6½ pixels off the middle. I tested whether giving the driver those seven pixels of room would buy it a better route around obstacles. The change was small enough to see in the first move. Three seconds into each race the trial steered left for one frame. The release kept its steering straight. [Side-by-side replay](using-the-stripe.mp4#t=2) · [Steering change](stripe.patch)

| 90-second stock run | Released driver | Wider steering | Change in time on green |
| --- | ---: | ---: | ---: |
| July 23 | 524 | 517 | −1.10 s |
| September 9 | 524 | 524 | +0.15 s |

Off Line resets its obstacle generator to 20260927. The July and September gateway seeds differed, but all four opening cameras gave identical obstacle coordinates at 1.2, 2.0 and 2.8 seconds. The two dates tested one stock course. [Public registry](https://github.com/YohanJaya/generalist-gaming-agent/blob/f610df2b725f7e4cbb3c44183455a10e7abed0c7/games.json)

All four races answered 449 of 449 turns and ended with the car still racing. Each game drew 1,800 frames. The last camera delivery was at 89.8 seconds, so the comparison covers 1,796 pictures per race. I checked all four final numbers against those pictures. The organizer returned a null score and saved 0.0 in each Parquet row. The table uses the on-screen points. [Four final score pictures](finish-scoreboards.jpg) · [Full counts and first controls](results.json)

On eight independent generated roads both cars finished, and the trial won two, lost five and tied one. It scored **6,490** against **6,502** for the release, with 276 hits against 272. The trial missed both score thresholds. I kept the released notebook. [Eight course scorecards and controls](courses/) · [Criteria recorded before play](registration.md) · [Experiment and outcome](https://github.com/lucronn/sdcp/issues/127)

## Reproduce the comparison

From the publishing checkout, use Python 3.12, the pinned practice dependencies, a C compiler, libjpeg, zstd and patch. The verifier fetches the original Linux archive, checks its SHA-256, and rebuilds both notebooks. It reconstructs the score from the camera, checks the Parquet rows, and replays all 3,600 generated-course decisions from the eight registered seeds.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/racing-health/scoring-width/verify.py /tmp/check-scoring-stripe
```

The optional `--exact-jpegs` compares the fixture renderer's JPEG bytes too. Use an empty, new path for each verification. Both drivers ran all 545 package tests. The first setup run stopped before launching a game because its edge-dodge check required the extra steering step to reach the exact center. The release retains that check. The trial test requires the same dodge and a return to the scoring band at both road edges. [Test change](trial-test.patch) · [Setup history](https://github.com/lucronn/sdcp/issues/127#issuecomment-7946791946)

The four original races ran in sequence on one x86-64 Linux worker. The release ran first in July and second in September. The archive includes original JPEGs, inputs, organizer receipts, timestamps and score rows. [Original camera and receipts](https://github.com/lucronn/sdcp/releases/download/scoring-stripe-width/four-stock-roads.tar.zst) · [Archive digest](archive.json) · [Capture job](https://github.com/lucronn/sdcp/actions/runs/51031548286)
