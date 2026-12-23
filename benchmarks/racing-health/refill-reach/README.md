# Two refills before the crash on road 563074

The selected Off Line driver crashed at 44.05 and 89.20 seconds on this practice road. Two blue squares passed the car on the right on each life. On the first life one square was visible at 42.20 seconds and the next at 42.60. The camera measured the road scrolling 7.5 pixels per tick. A search through the pictured road found a clear route to each square after accounting for all four keys already accepted. At 43.20 seconds neither square had a clear route from that decision. [All decision pictures, queues and paths](approaches.json) · [Original recording](https://github.com/lucronn/sdcp/releases/download/racing-before-the-descent/descent2.tar.zst)

## Results

The route to the second square collected the first on the way. In both lives, the pickups came four frames apart, or **0.20 seconds**. Both cars stayed alive until time ran out. On each of the routes aimed at the first square, the car collected one refill and later crashed. [Watch the 39-second comparison](refill.mp4) · [Frame-by-frame measurements](measurements.json) · [Printed scores](scorecards.png)

| Affected life | Contest driver | First square alone | Both squares |
| --- | --- | --- | --- |
| First | 233 points, crash at 44.05 s | 237 points, crash at 45.20 s | **639 points, finished 120 s** |
| Second | 241 points, crash at 89.20 s | 236 points, crash at 89.15 s | **403 points, finished 120 s** |

Each column compares the same life in separate full races. Both second-life interventions reproduced the original 233-point first life. The ordinary contest driver resumed steering as soon as each registered sequence ended. The control reproduced every earlier move and picture. The five native captures each contain **599 decisions and 2,396 camera frames**. The trial notebooks replayed every choice, the organizer's accepted key timelines matched the plans, and each camera matched the control until its intervention could take effect. [All five races](https://github.com/lucronn/sdcp/releases/tag/racing-refill-reach) · [Native organizer run](https://github.com/lucronn/sdcp/actions/runs/51443294633) · [Archive identities](archives.json)

The first successful trip picked up the squares at **43.60 and 43.80 seconds**. The second picked them up at **87.50 and 87.70**. For each pickup the square disappeared at the car, the central colored fill rose, and the square was still absent when the car moved clear. At that same moment it remained visible in the control race. On the second life the first square disappeared where its edge met the measured car edge. The frame after that shows the car crossing its position.

The planning cost explains a question for the next test. The driver's initial allowance for either two-square run was nine ticks off the stripe. Counting from the first tick the intervention controlled, the first refill arrived after eight off-stripe ticks on life one and six on life two. Reaching the second took twelve and ten controllable off-stripe ticks cumulatively. On life one, four earlier off-stripe ticks were already committed when the route was chosen. Counting those as well puts the first pickup at twelve ticks against an estimate of nine. On life two, the committed ticks stayed on the stripe. The old estimate priced a return trip at fifteen and thirteen ticks. These are measured opportunities on one road. The public contest entry still uses the previously selected driver. [Follow the two-refill rule on new roads](https://github.com/lucronn/sdcp/issues/172)

## Registered native comparison

Play five independent two-minute races on road 563074 with the public organizer interface on Ubuntu. Use the exact selected notebook as control. Test the first clear opportunity to reach each square in each of the two lives. Each diagnostic starts only when its registered camera and decision frame match, sends the computed route in four-tick replies, waits for any spare ticks in its final reply and then hands all subsequent decisions back to the selected driver. [Frozen moves](choices.json) · [Participant identities](builds.json) · [Implementation](experiment.py)

The route search minimizes ticks off the scoring stripe, then time to contact and then movement. It checks an 18-pixel footprint against the visible orange edge at both neighboring integer scroll offsets, keeps the footprint inside the photographed field, and requires at least four pixels of overlap with the visible part of the blue square on both axes. The stripe and car come from the decision picture. The earlier and later squares are matched by their position and measured scroll. Each tick's footprint after the already scheduled input is checked separately. The analysis addresses the normal five cardinal/neutral choices the driver uses. The actual collection and subsequent fill have to be seen in the new race.

Require 599 replies, 2,396 recorded pictures, the same opening, and an exact independent replay of each entrant. The control must match the earlier road. Each intervention must preserve all inputs before the change and all pictures through the first possible effect. Verify its keys against the organizer timeline and compare pictures surrounding predicted contact for square disappearance at the car and visible colored fill before and after. Compare the affected life's score and end time separately. Keep interrupted attempts and allow one repeat for a missing clock. These four road-specific practice notebooks are diagnostic. [Public experiment](https://github.com/lucronn/sdcp/issues/171)

## Reproduce the comparison

Use Python 3.12 or newer, a C compiler, zstd, NumPy, Pillow and Polars. The organizer kit directory must match the published practice kit. Start from the repository root and give the verifier a fresh output directory.

```sh
mkdir -p /tmp/refill-inputs
gh release download racing-refill-reach -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/refill-inputs
gh release download racing-before-the-descent -R lucronn/sdcp -p descent2.tar.zst -p practice-source.tar.gz --dir /tmp/refill-inputs
python benchmarks/racing-health/refill-reach/verify.py /tmp/refill-inputs /tmp/refill-inputs/practice-source.tar.gz /path/to/organizer-kit /tmp/refill-rebuild
```
