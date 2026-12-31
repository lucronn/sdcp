# SDCP’s road controller in a general gaming agent

Submitted version 2 uses Ertuğrul Özer’s offline vision-language player for unfamiliar games. Its dispatcher sends three public sample games to their upstream controllers. On Off Line, it uses SDCP revision 68 to read the car, track, hazards and pickups from the supplied camera and return keyboard actions through the organizer’s SDK. Private version 3 also uses the SDCP controller for Cavebots. [Upstream version 23](https://www.kaggle.com/code/ozertuu/gga-agent-0-429?scriptVersionId=384933581) · [Revision 68](../round-entry/known-grid/README.md) · [Version 2 build inputs](build.json) · [Version 3 GPU receipt](cavebots/gpu-save.json)

## Official public score

Kaggle completed submission **60761579** at a public score of **0.342**, up **0.177** from the previous best of 0.165. The account's submission history and the lookup for that reference agreed. At 15:39 UTC on December 31 the public standings placed the team **1,951st of 4,126**. The earlier board snapshot at 05:45 UTC had placed it 2,708th of 4,094. [Kaggle submission receipt](ranked-v2.json) · [Public standings snapshot](leaderboard-v2.json) · [Earlier standings](../public-calibration/leaderboard-r50.json)

The ranked score averages sixteen games. The four downloadable games can contribute up to 0.250 to that average. Version 2 used SDCP for Off Line, the upstream scripts for the other three published games, and the offline general player for unfamiliar games. The instruction reader and button-press predictor were evaluated separately. [Competition scoring rules](../public-calibration/README.md) · [Instruction reader](../round-entry/control-reader/README.md) · [Button-press predictor](../round-entry/press-forecast/README.md)

## Off Line in public practice

| Controller | Camera-confirmed peak | Normalized at 781 | Decisions | Missed decision slots | Refused or dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Upstream | 1,067 | 1.0 | 2,950 | 49 | 0 |
| SDCP revision 68 | 3,534 | 1.0 | 2,996 | 3 | 0 |

Both episodes ran for 600 game seconds at 20 frames per second on seed 3116767263. The opening camera and obstacle layout matched. The gateway’s raw-score field was empty in local practice. The upstream result card and SDCP’s final racing HUD supplied the readings. The game kept advancing during decisions, and every delivered action with a following observation had a successful receipt. Both readings reached the organizer’s per-game ceiling, so the build selected the verified SDCP route. [Matched measurements](off-line.json) · [Upstream result card](upstream-peak.jpg) · [SDCP final HUD](sdcp-peak.jpg)

The paired recording shows the first twelve game seconds at five delivered pictures per second. The labels show the action each controller returned on that picture. [Watch the paired opening](../../media/practice-demos/ranked-vision/off-line-opening.mp4)

## The three upstream game controllers

I matched the installed dispatcher and all three solver modules to private version 2, then ran one organizer session through Blarglike, Cavebots and Asteroid Capitalist. Each game had 600 seconds on the December 23 practice clock with seed salt `selected-entry-dec23`. The organizer supplied the human references. The game cameras supplied the readings. [Measured games and source hashes](public-games/measurements.json)

| Game | Camera reading | Human reference | Missed decision slots |
| --- | --- | ---: | ---: |
| Blarglike | 2,618 points | 902 points | 5 |
| Cavebots | 280 seconds on the longest defeat card | 600 seconds | 0 |
| Asteroid Capitalist | $7,370 in one life, $11,630 across lives | $5,760 | 3 |

Blarglike and both interpretations of the Asteroid balance reached the normalized ceiling of 1.0. In Cavebots, the first battle HUD stayed visible for 283.4 seconds and the result card printed 280 seconds. The second defeat card printed 141 seconds. The final battle was still on screen when local practice ended. The earlier SDCP notebook kept the battle HUD on screen for 599.0 seconds on the same seed. [Blarglike peak](public-games/blarglike-peak.jpg) · [Cavebots defeat card](public-games/cavebots-defeat.jpg) · [Earlier SDCP measurement](../public-calibration/ranked.json)

All 8,986 actions with a following observation had a matching successful delivery receipt. The gateway recorded zero input timeouts, refusals and drops. Its local raw-score fields were empty. The archive contains the three episode receipts, turn logs and selected camera frames. [Download the evidence](public-games/episodes.tar.xz)

## Two ten-minute Cavebots battles

SDCP revision 68 kept the battle HUD visible from game second 0.8 through 599.8 on both registered seeds. Each battle was still running at the last decision. The upstream controller in ranked version 2 saw two defeat cards on each seed. The table reports the longest uninterrupted span of battle pictures and the longest clock actually printed on a defeat card. [Measurements and controller selection](cavebots/measurements.json) · [Turn logs, original camera frames and seed registration](cavebots/episodes.tar.xz)

| Practice seed | Upstream battle HUD | Upstream defeat card | SDCP battle HUD | SDCP at the last decision |
| --- | ---: | ---: | ---: | --- |
| 1663227241, published | 283.4 s | 280 s | 599.0 s | Battle active |
| 1151917356, fresh | 391.2 s | 387 s | 599.0 s | Battle active |

Each pair received the same opening picture. All four episodes reached 600 game seconds, and all 11,992 actions with a following observation matched a successful delivery receipt. There were zero missed decision slots. I selected SDCP for the next Cavebots entry. [Watch the opening on the published seed](../../media/practice-demos/ranked-vision/cavebots-opening.mp4)

The packaged controller reproduced all 224 recorded actions twice, with the public ID and with only the brief. Kaggle returned all 44 matching cells for private version 3. Its JPEG accelerator compiled and its offline vision model correctly named both test images. [Package fingerprints](cavebots/packaging.json) · [Matched actions](cavebots/actions.jsonl) · [Episode resets](cavebots/replay.json) · [GPU verification](cavebots/gpu-save.json)

## Action parity

The packaged controller and the ordinary revision 68 notebook answered the same 74 recorded organizer requests. They agreed on two key presses, 18 sequences and 54 skips. With the public ID, title and genre removed, the written brief routed all 74 observations to the same answers. Road state persisted between turns and restarted on the next episode, a reload and a relaunch. The unfamiliar brief reached the general fallback. [Verification](replay.json) · [Per-request actions and camera request hashes](replay-actions.jsonl)

The instruction reader and button-press forecast remain trained offline experiments. Their measurements are available separately. [Instruction reader](../round-entry/control-reader/README.md) · [Button-press forecast](../round-entry/press-forecast/README.md)

## Hosted inference

The first private save stopped when the bundled PyTorch runtime reported CUDA unavailable. Kaggle had also mounted a gzip archive from cache-builder version 76. I verified its 7,215,554,546-byte size and prefix against the public artifact and ran a CUDA tensor operation on the account’s RTX PRO 6000. The second save used the tested GPU image and cache. [First-save result](first-save.json) · [Qualified inputs](build.json)

Private version 2 returned all 41 matching cells. The model warmed up at 505 seconds and correctly named two images, “Red” and “Blue,” with networking disabled. The organizer emitted its required ordinary-save placeholder. Kaggle accepted ranked submission 60761579 at 08:21 UTC on December 31. [GPU responses and parquet receipt](gpu-save.json)

## General player on DIVARR and PARKING

I ran two one-minute games where SDCP revision 68 had scored zero. DIVARR uses taps and PARKING uses holds. Both used the previously registered seed, English controls and 20 Hz clock. The organizer supplied the brief, camera, held inputs and delivery receipts. The game ID, title and genre were omitted from the player’s observations. [Registered games and seeds](../round-entry/gesture-roles/registration.json) · [Earlier SDCP episodes](../round-entry/gesture-roles/README.md)

| Game | SDCP r68 points | SDCP r72 points | Ranked v2 practice points | Successful model responses during play | Decisions | Missed slots |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DIVARR | 0 | 52 | 72 | 86 | 127 | 172 |
| PARKING | 0 | 0 | 122 | 89 | 211 | 88 |

The practice gateway’s raw-score fields were empty. The referee read 72 on DIVARR frames 336 and 337 and 122 on PARKING frames 666 and 667. It reconciled all 336 follow-up receipts with the issued actions. The median reply took 301 ms in DIVARR and 41 ms in PARKING against a 200 ms decision interval. Each game was measured on one seed. [DIVARR score frame](general-practice/divarr-score.jpg) · [PARKING score frame](general-practice/parking-score.jpg) · [Independent regrade and reply timings](general-practice/measurements.json)

The separate private GPU notebook preserved all 41 submitted player cells. Kaggle returned all 43 rehearsal cells and Flash-Next was ready at 336.361 seconds, inside the 810-second startup window. The model named the red and blue startup images before either game. The table counts successful model responses logged during each game. The archive contains the original delivered JPEGs, turn ledgers, gateway receipts and model-server log excerpts. [GPU and startup responses](general-practice/gpu-save.json) · [Download the two episodes](general-practice/episodes.tar.gz) · [Pixel-font referee](../round-entry/one-key/counter.py)

The six-second recording pairs consecutive camera frames from each game at their original 20 frames per second. The two clocks show DIVARR from 16.80 to 22.75 seconds and PARKING from 30.30 to 36.25 seconds. [Watch the camera excerpts](../../media/practice-demos/ranked-vision/divarr-parking.mp4) · [Game license](../round-entry/one-key/LICENSE.txt) · [Runtime license](../round-entry/one-key/runtime-LICENSE.txt)
