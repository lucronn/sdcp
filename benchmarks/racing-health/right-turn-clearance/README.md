# Does an extra 50 milliseconds of steering clear the debris?

On practice road 680443 the selected driver steered right for 50 milliseconds, then back toward the stripe. It made the same choice on a second life. The car disappeared under orange debris both times. The crash screens appeared at 45.90 and 91.75 seconds and showed 259 and 258 points. [Original camera and scores](../camera-road-horizon/unseen.json)

## Registered comparison

Run the released notebook again and test three one-reply substitutions independently on each life. The first approach starts at 44.40 s and the second at 90.20 s.

| One changed reply | Right steering sent | Other directions in that reply |
| --- | ---: | --- |
| Earlier by 0.20 s | 0.05 s | Wait for the remaining three ticks |
| Same decision | 0.10 s | Wait for the remaining two ticks |
| Same decision | 0.15 s | Wait for the remaining tick |

Every later choice belongs to the released driver. Match the photos and accepted keys before the change and require a complete two-minute race, all 599 controls and 2,396 pictures. Check car visibility and pictured health at the original overlap and 0.20 and 0.40 seconds later. Count an improvement only if the affected life both lasts longer and earns more points. Keep every first attempt. Allow one repeat only for a missing clock, request or matching prefix. The fresh unmodified control must match all the original pictures and requests. These six interventions test a cause on one road. They are ineligible for the contest notebook. [Registered pictures and replies](choices.json) · [Notebook identities](builds.json)

## Seven complete races

One extra 50-millisecond tick saved the first life. The racer finished with **680 points**, up from **259**. On the second life it took **two** extra ticks to finish with **416**, up from **258**. Adding a tap 0.20 seconds earlier left both crash times and scores unchanged. [Watch both approaches](steering.mp4#t=0.1)

| Total right steering in the changed reply | First-life points | First-life end | Second-life points | Second-life end |
| --- | ---: | ---: | ---: | ---: |
| Original 50 ms | 259 | Crash at 45.90 s | 258 | Crash at 91.75 s |
| Add an earlier 50 ms tap | 259 | Crash at 45.90 s | 258 | Crash at 91.75 s |
| 100 ms at the original decision | **680** | **120 s finish** | 258 | Crash at 91.45 s |
| 150 ms at the original decision | 258 | Crash at 45.65 s | **416** | **120 s finish** |

All seven first attempts had a complete clock. The fresh control reproduced the original 599 requests and 2,396 participant pictures. Every intervention matched the original controls and camera up to its first possible effect. Each 120-second finish ran to the time limit with the affected life still active. The second-life tests kept the original 259-point first life. [Measured scores, clocks and steering](results.json) · [Scorecard photographs](scorecards.png) · [Linux jobs](https://github.com/lucronn/sdcp/actions/runs/51306929052)

## What happened after the hit?

The two lives showed identical pictures when the racer chose the turn and 0.20 seconds later. On the next native picture the measured blue and purple fill of the car fell from 77% to 35% on life one and 29% on life two, with orange particles overlapping it. This happened one frame *before* the extra steering tick could change the picture. Holding the key longer changed the recovery.

At the first scheduled picture after impact, both successful runs requested **up, right, up, up**. The unsuccessful duration on each life requested **up four times**. Testing just that later right tap would show whether it explains the recovery. The six frame-specific probes are diagnostic. The [selected contest notebook](https://github.com/lucronn/sdcp/releases/tag/camera-horizon-racer) uses its general road reader.

Download the seven [original camera and control archives](https://github.com/lucronn/sdcp/releases/tag/racing-right-turn-clearance). Their sizes, hashes and source jobs are in [the manifest](archives.json). Run `python verify.py /tmp/clearance-replay` with the public practice requirements and the libjpeg development headers to rebuild the seven notebooks, replay the delivered controls and reproduce the table.
