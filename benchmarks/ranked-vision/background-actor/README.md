# Playing while the vision model thinks

I ran private Ranked Vision v3 and a player that moves the Flash-Next actor into a background thread on the same eight openings. Each game ran for one minute on Kaggle's offline RTX PRO 6000. The game advanced at 20 frames per second and offered a new decision every four frames. The organizer gave each player the camera, objective, controls and input receipts. The opening JPEG matched in each pair. [Registered schedule](schedule.json) · [Scoring plan](comparison-plan.json)

| Game | Version 3 points | Background actor points | Version 3 missed slots | Background actor missed slots |
| --- | ---: | ---: | ---: | ---: |
| DIVARR | 57 | 172 | 143 | 1 |
| PARKING | 938 | 335 | 154 | 0 |
| Moving bullseyes | 8 | 8 | 99 | 1 |
| Traffic crossing | 8 | 5 | 101 | 1 |
| Jewel swaps | 5 | 1 | 67 | 0 |
| Apple delivery | 8 | 8 | 13 | 0 |
| Paddle returns | 7 | 6 | 117 | 0 |
| Warehouse | 2 | 2 | 127 | 0 |

The independent referee re-read the counters on consecutive camera frames and matched every available follow-up receipt to the preceding action. The background actor received 2,389 of 2,392 decision slots. Version 3 received 1,571. Flash-Next answered during every episode in both runs. The equal-weight practice measure favored version 3, 0.817708 to 0.718750. The two one-button reference values came from earlier practice runs. Each of the other six games has eight scoring lights. [Comparison](comparison.json) · [Version 3 camera measurements](baseline-games.json) · [Actor camera measurements](actor-games.json) · [Version 3 GPU receipt](baseline-gpu.json) · [Actor GPU receipt](actor-gpu.json)

The DIVARR film shows the same 240 game frames from 47.20 through 59.15 seconds, with the latest issued reply below each camera. The full minute ended at peaks of 57 and 172 points. [Watch the paired cameras](../../../media/practice-demos/ranked-vision/background-actor-divarr.mp4) · [Source frames and video checksum](film.json)

## The trained instruction reader played four local episodes

I loaded the fitted two-layer BERT instruction reader on the Mac and gave it the one-button opening. When it accepted the instruction, the SDCP controller chose presses from the gesture legend and current pictures. Across two seeds, DIVARR scored 52 and 56. PARKING scored 32 and 31. The organizer delivered 1,195 of 1,196 decision slots. These scores measure the reader and controller together. [Mini-model plan](mini-plan.json) · [Camera-confirmed gameplay](mini-games.json) · [Trained reader and weights](../../round-entry/control-reader/README.md)

The official ranked entry for this work remains submission 60761579, version 2, at 0.342. The comparison above uses private practice runs. [Verified Kaggle score](../ranked-v2.json)
