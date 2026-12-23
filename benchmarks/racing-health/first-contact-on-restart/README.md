# One right turn on the eight-crash road

The selected driver crashed eight times on Off Line practice road 507116. I replayed the same two minutes five times to see what one steering decision cost. On the fifth life, skipping a right turn changed a **61-point crash at 71.70 seconds** into a **314-point finish at 120 seconds**. On the first life the same change made the car crash **5.80 seconds earlier** with 61 points instead of 95. Much later in that run it reached 407. [Watch the 39-second comparison](contact.mp4#t=0.1) · [Frame-by-frame measurements](measurements.json) · [Printed scorecards](scorecards.png)

| Practice run | First life | Fifth life | All crash cards, in order | Score at time limit | Best score |
| --- | --- | --- | --- | ---: | ---: |
| Selected driver | 95 at 16.65 s | 61 at 71.70 s | 95, 93, 56, 97, 61, 61, 92, 97 | 17 | 97 |
| Skip right on life one | 61 at 10.85 s | 407 at finish | 61, 58, 56, 61 | 407 | 407 |
| Skip right on life five | 95 at 16.65 s | 314 at finish | 95, 93, 56, 97 | 314 | 314 |
| Steer left on life one | 59 at 10.85 s | 92 at 71.90 s | 59, 57, 85, 93, 92, 92, 56, 57 | 54 | 93 |
| Steer left on life five | 95 at 16.65 s | 93 at 77.45 s | 95, 93, 56, 97, 93, 95, 61, 60 | 23 | 97 |

Times are measured from the start of the round. Each fifth-life change preserved all four earlier crash scores and times. Every run completed its first attempt. Each notebook replayed its own 599 replies, and the unchanged driver reproduced the original 2,396 pictures. On each experimental driver's own pictures, its only disagreement with the selected notebook was the registered reply. The first changed pictures were 52 and 1268 for the omissions, 50 and 1266 for the left turns. The points above come from the game screen. The practice gateway returned a null score and saved zero on all five runs. [Original and rebuilt notebook identities](builds.json) · [Recordings and checksums](archives.json) · [Download the native runs](https://github.com/lucronn/sdcp/releases/tag/racing-first-contact-road)

## What the camera caught

On each life the original picture showed two blue refills. The route search found no clear path to either after the four already queued moves. Skipping the right turn took no more steering. The alternate experiment used one neutral tick and three left ticks. All three cars later showed **8 of 16 gauge rows** for three consecutive unobstructed pictures, starting at 3.65 seconds on life one and 64.50 on life five. The later score gain came after this shared reading.

At the very next decision, each left-turn car requested four right ticks. From that new picture, the first right tick projected into orange. A one-second clear route still appeared, starting with four up ticks. The ordinary driver chose right on both cars. Across the original 16 roads, 28 of 9,584 decisions had the same short horizontal reversal in either direction. Seven had a full gauge, confirmed motion, a blocked return and a clear escape. All seven occurred on road 507116. I kept the selected contest notebook. [Accepted next moves and camera differences](life-openings.json) · [Sixteen-road camera survey](reversals.json) · [Next steering test](https://github.com/lucronn/sdcp/issues/174)

## Reproduce the comparison

From this directory, use Python 3.12+, NumPy, Pillow, Polars, a C compiler and zstd. The organizer kit directory contains the public `gga` package. Pick a new output directory. The verifier checks 102 organizer file hashes, rebuilds five notebooks and replays both the original packets and every native drive. To recreate the film, use FFmpeg with libx264.

```sh
gh release download racing-first-contact-road -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/contact-input
gh release download racing-paired-refill-route -R lucronn/sdcp -p pair14.tar.zst --dir /tmp/contact-input
gh release download racing-before-the-descent -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/contact-input
python verify.py /tmp/contact-input /tmp/contact-input/practice-source.tar.gz /path/to/organizer-kit /tmp/contact-rebuilt
python contact_film.py /tmp/contact-rebuilt /tmp/contact.mp4
```

[Camera survey script](reversals.py) takes the 16 unpacked `pair1` through `pair16` directories from the preceding release, the rebuilt `pins/control/player` directory and the organizer kit. Pass `--check` to compare the result with the published survey.

## Registered comparisons

The selected racer crashed eight times on practice road 507116. On the first and fifth lives, a decision queued three neutral ticks followed by one right tick. The car moved right beside an orange square. On each camera, its colored gauge went from 16 rows to seven at contact. [Original practice road](../paired-refill-route/results.json) · [Registered steering and camera hashes](https://github.com/lucronn/sdcp/issues/173#issuecomment-8010532870)

Run the selected notebook and two separate practice copies for two minutes each. In one copy, omit the right tick at request 44. In the other, omit it at request 1260. The accepted change can first affect pictures 52 and 1268 respectively. Keep all other decisions under the ordinary driver's control. Rebuild the three notebooks before play. Verify the delivered controls, common picture prefix, visible clearance, first clear gauge, affected life score and elapsed survival. The unchanged control must reproduce all 599 decisions and 2,396 pictures. Retain each incomplete first attempt and allow it one repeat. Count a recovery only when the affected life lasts longer and scores more. These registered interventions are practice-only. [Frozen replies](choices.json) · [Notebook identities](builds.json)

## Second registration from the original camera

On both lives, the earlier pictures offered a fully pictured one-second route even after the ordinary four-tick reply. On the chosen decision, the ordinary reply and the four neutral ticks both project into orange on tick eight. The 20-tick search finds a clear route when it can change the reply: one neutral tick followed by three left ticks. Freeze two further practice copies with only that opening. After those four ticks, the ordinary driver chooses its own moves. Measure them against the same unmodified control and report them separately from the two original omissions. The search uses the four already queued controls, five cardinal choices, observed orange motion and an 18-by-18 footprint. It ranks clear paths by time on the scoring stripe and then by total moving ticks. [Projected routes](clearance.json) · [Recompute the projection](clearance.py)
