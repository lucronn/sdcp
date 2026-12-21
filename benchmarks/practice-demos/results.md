# Practice demo scorecards

Measurements from the archived runs shown in the [progress tracker](https://lucronn.github.io/sdcp/). Each section includes the study name and the SHA-256 of its original report.

## Model speed trial

I timed 12 GPT models on the same race pictures. GPT-6.2 Sol had the quickest median in the final, 1.84 s. Then I let it drive. The winner is a gateway-reported model identifier. Every driver saw the same five pictures. I took the three quickest into a fresh session and timed seven different pictures. I counted the whole wait for a legal move, including the network. The clock started after a warm-up. Each picture went to one model at a time, in shuffled order. The timing ends after organizer validation. Warm-ups, shared starts and session setup are outside the measured turns. All trials use low reasoning effort and account-default service settings. The gateway reported the following tier for successful qualification turns: priority.

Screening completed 60 valid replies from 60 attempts. The final completed 21 from 21. Ranking uses median, then nearest-rank p95, then identifier. An incomplete model never advances.

| Model | Five-picture screening median | Seven-picture final median |
| --- | ---: | ---: |
| gpt-6.2-sol | 1.76 s | 1.84 s |
| gpt-5.6-luna | 1.69 s | 2.13 s |
| gpt-6.2-astra | 1.90 s | 2.31 s |
| gpt-6.3-astra | 1.94 s | — |
| gpt-6.1-terra | 1.99 s | — |
| gpt-6-sol | 2.09 s | — |
| gpt-6-luna | 2.25 s | — |
| gpt-5.6-sol | 2.33 s | — |
| gpt-5.6-terra | 2.45 s | — |
| gpt-5.5 | 2.46 s | — |
| gpt-6-astra | 2.46 s | — |
| gpt-6.1-sol | 2.97 s | — |

Two fresh independent organizer Off Line pairs used seed 996208181, 60 game seconds, 20 frames per second, and the same two menu presses. SDCP went first in pair one, the hosted model in pair two. The referee verified each of 4,800 original JPEGs, the source picture attached to every decision, three opening pictures and three initial road samples across each pair.

| Race | Driver | Best pictured | Peak by 12 s | Applied by 12 s | Applied / returned | Median | P95 | Within 200 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Race 1 | GPT-6.2 Sol | 85 | 46 | 6 | 25 / 26 | 2180.61 ms | 2908.36 ms | 0 / 26 |
| Race 1 | SDCP | 346 | 62 | 57 | 297 / 297 | 3.04 ms | 4.70 ms | 297 / 297 |
| Race 2 | GPT-6.2 Sol | 87 | 46 | 7 | 29 / 29 | 1903.24 ms | 2705.70 ms | 0 / 29 |
| Race 2 | SDCP | 346 | 62 | 57 | 297 / 297 | 2.92 ms | 4.72 ms | 297 / 297 |

Across both races, GPT-6.2 Sol took 1.99 s per move. My local SDCP driver took 3 ms. Both are medians. Timing includes the hosted model round trip. Applied counts include acknowledged requests to keep the current keys. The returned count and timing include a decision that reaches the referee after the game ends. The local release was specialized for Off Line. These two repetitions on one fixed practice course compare complete drivers and give no Kaggle leaderboard score. Other hardware, service settings, times and courses can produce different results.

Archived study `race-the-quickest-available-vision-driver` · Report SHA-256 `af0cb26337f162fb5dc534ed6d45213f7e328b2e196204b5819148eb2b8d3a2d`

## Running and paused clocks

Off Line, organizer practice on macOS. Each arm starts its own game and sees only its current 640 × 640 JPEG, the public game description, inputs and clock. Both drivers received the same two Space presses to launch the race. The first three decision-point images and three upper-road samples were compared across each pair. The normal organizer clock continued running during each live reply. The equal-opportunity run paused the same game between turns and applied both programs four frames after their source observation. The original running order was GPT first in pair one and SDCP first in pair two. Both model sessions and the paced session started with fresh context and a protocol warm-up.

GPT-6.3 Astra used low reasoning effort, arrow-key programs and no tools. SDCP used the released local racing policy from the notebook. No model output or referee reading went to the other driver. The clock comparison includes hosted inference and transport. The comparison covers complete drivers on one fixed course. The model, decision code and hosting differ between arms.

| Run | Driver | Best pictured score | Applied / returned driving decisions | Median dispatch to reply | 95th percentile | Replies missing the deadline |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Race 1 | GPT-6.3 Astra | 90 | 18 / 19 | 2972.75 ms | 7586.60 ms | 1 |
| Race 1 | SDCP | 346 | 297 / 297 | 2.86 ms | 5.49 ms | 0 |
| Race 2 | GPT-6.3 Astra | 77 | 17 / 18 | 2816.08 ms | 7052.45 ms | 1 |
| Race 2 | SDCP | 346 | 297 / 297 | 3.54 ms | 5.59 ms | 0 |
| Paced race | GPT-6.3 Astra | 59 | 57 / 57 | 3256.03 ms | 5652.21 ms | 0 |
| Paced race | SDCP | 62 | 57 / 57 | 4.28 ms | 19.50 ms | 0 |

At the first 240 frames of each real-time trial, GPT peaked at 46 and SDCP at 62. Across the same 240 frames of the paced trial the corresponding scores were 59 and 62. Both measurements cover twelve game seconds.

Across both live races, GPT took 2.9 seconds per answer and SDCP took 3 milliseconds. Medians include the round trip to the hosted model.

Score is the highest corroborated score on the public HUD or a finished-game card during the time budget, including restarts. Every returned driving decision is timed, including a reply that completed after the episode ended. Shared startup presses are excluded. Applied counts include acknowledged requests to keep the current key program. Frame-level inputs reflect keys actually held.

Archived study `compare-a-plain-vision-agent-on-the-racing-clock` · Report SHA-256 `3abeb851974d2e2213157af71d1976581458265f48cc5bf28009b9920f9ff879`

## One obstacle

At frame 212 of the Mac candidate race the driver returned three left-arrow frames followed by one up-arrow frame. Frame 216 records the held left key. By frame 220 the pictured car had moved 18 normalized pixels to the left. For the controlled replay we decoded the original JPEG for frame 212 and used lossless RGB copies for the test and moved one orange obstacle in this current RGB picture. The previous 52 observations, earlier strip pictures, controls, clock and agent state were held constant. Both policy versions returned the original key program on the unedited control. The full traced route also matched the one computed from the original JPEG.

Moving the block 16 full-resolution pixels left produced two empty frames, one right-arrow frame and a release. Moving it 48 pixels left produced a skip with no key already down. The player includes all 97 tested offsets. Every response came from a fresh copy of the same pre-decision agent. The checked projection extends the solver’s prefix on the same measured costs and overlays its planned path on the frozen road. The alternate pictures demonstrate steering decisions. Only the recorded branch has a subsequent gameplay outcome.

The last shot comes from a separate selected-crop experiment on a Linux desktop. The two recorded racing pictures and the 8 × 8 map are the stored example for organizer frames 116 and 120. Independent pixel comparison confirmed the car’s region stayed identical while other regions changed. Across 42 presentations the median replies measured 13,159.5 bytes for the image and 334 bytes for the map. The VM examined real pixels locally.

Archived study `solve-routes-from-visible-contact-rows` · Report SHA-256 `b9db52e989d86ee04f6d34475bbc4896c309a0789b160d98d2cfcd6f34ee5281`

## Four-game session

The Mac ran the installed Blarglike confirmed-walks notebook once through the public Kaggle practice gateway. It played Asteroid Capitalist, Off Line, Cavebots and Blarglike for 45 game seconds each. Each episode delivered 224 decisions and 896 consecutive original 20 fps pictures. The notebook received no manual controls. The gateway recorded zero errors, refusals or dropped replies. Its raw competition scores were unavailable.

- Asteroid Capitalist records simultaneous flight keys, pointer coordinates and a held mouse button while the pictured cash balance rises.
- Off Line shows the car at horizontal positions 128, 104 and 128 across three actual decisions. The dark overlay displays the lane, obstacles and pickups read from the delivered decision picture and outlines the pictured car. It updates on the actual decision cadence.
- Cavebots shows the generator offer on frame 360, the Q input on frame 364 and the balance change from 11 stone to 5 on frame 368. The recipe also required one iron.
- Blarglike shows the robot next to the stairs on floor two on frame 196 and the new floor on the following picture.

The 30.05-second film uses four continuous excerpts at game speed and ends with a montage of the four separate recordings. The local player contains all four complete observation streams. Each full clip lasts 44.8 seconds, covering frames 1–896 of its 45-second game. The overlay uses the returned held state and scheduled program at the selected frame.

All 3,584 original picture hashes were checked against the capture index. All 896 decision-picture hashes agreed with the practice ledger. Independent video decoding compared 31 frames of the finished edit with the source compositions and nine frames from each complete recording with the original game photos. Chrome played the editor’s cut and all four recordings at desktop and mobile widths. Switching, seeking and pointer visibility were checked.

Archived study `show-the-notebook-playing-four-games` · Report SHA-256 `4fb07859506196b9503a22dcd8afed20b83e23246ebc8110cd95fa514545331c`

## Sixteen steps

The two frozen contest notebooks played four public Blarglike practice mazes. Both versions saw the same dated opening and seed in each pair. The organizer uses 20 game frames per second and offers one decision every four frames. Each short episode lasted 75 game seconds. The March episode lasted 600. The scores below are the highest values read from the on-screen HUD.

| Daily maze | Host | Previous peak | Trial peak | Previous average best | Trial average best | Verified extensions |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2026-12-08 | Mac | 119 | 153 | 49.92 | 53.98 | 51 |
| 2026-06-09 | Linux guest | 105 | 136 | 38.46 | 43.26 | 33 |
| 2026-11-24 | Linux guest | 28 | 28 | 16.23 | 17.03 | 38 |
| 2026-03-23 | Mac | 7,383 | 8,892 | 2,480.94 | 2,922.45 | 352 |

Average best carries the highest pictured floor × nutrients score forward to each scheduled decision. The three short mazes receive equal weight in the ratio. Their average ratio was 1.0852.

The December clip shows 16 consecutive steps on floor seven. Timing starts at the first picture of the same starting tile and ends at the first picture of the sixteenth step. All 17 pictured positions match in order. Both robots start with 43 battery units and finish with 27. The control takes 4.8 game seconds and the trial takes 3.4. The 20.3-second portrait film plays both original observation sequences at half speed. The final card uses original JPEGs from the two displayed score peaks.

The film was decoded end to end. At 27 timestamps the decoded frame was compared with its source composition. The highest mean channel difference was 2.74 on a 0–255 scale. The local preview also played and advanced in Chrome.

Archived study `continue-confirmed-maze-walks` · Report SHA-256 `533d89c8a736d366ed1c1430024abc5aaa29aa58160eda0777c6a94a94b72add`

## Five spots per block

Cavebots reads five points around each of 336 blocks. SDCP previously copied all 360,000 source pixels into NumPy for this read. Its new frame keeps the decoded RGB storage and performs the two bilinear filter passes at the requested points. Each full-board read still decodes the JPEG. The policy receives the same 1,680 colors. A HUD-only check still requests its original strip.

The two archived three-minute episodes contain 899 turns apiece. Both readers received the same JPEGs, times, pointer receipts and actions. Which implementation ran first alternated by turn. Timing covers the whole policy decision, including JPEG decode and any deferred board read. It excludes loading the saved JPEG from disk.

| Host | Recording | Board scans | Sampling CPU median, ms | Board decision CPU median, ms | All decisions CPU p95, ms | All decisions total CPU, ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| VPS | VPS | 172 | 0.519 → 0.041 | 4.55 → 3.75 | 5.00 → 4.23 | 1577 → 1434 |
| VPS | Mac | 157 | 0.599 → 0.041 | 4.71 → 4.08 | 5.51 → 4.67 | 1679 → 1533 |
| Mac | VPS | 172 | 0.268 → 0.015 | 2.63 → 2.31 | 2.99 → 2.65 | 982 → 934 |
| Mac | Mac | 157 | 0.279 → 0.016 | 2.78 → 2.44 | 3.24 → 2.98 | 1052 → 995 |

Across the two distinct recordings, all 1,798 decisions, manager states, scene labels and purchase events matched. All 329 board scans went through the new native sampler. Their tile maps matched the dense reference, and every one of the 552,720 sampled RGB triplets matched the full Pillow enlargement. The recordings contained seven pictured purchases. Each host independently checked the same two recordings.

A separate playback measured wall-clock decision time as well as thread CPU. Each host had finished its local Cavebots practice before these measurements.

| Host | Recording | Board decision median elapsed, ms | p95 elapsed across all turns, ms |
| --- | --- | ---: | ---: |
| VPS | VPS | 4.50 → 3.67 | 4.94 → 4.17 |
| VPS | Mac | 4.75 → 3.80 | 5.42 → 4.67 |
| Mac | VPS | 2.46 → 2.18 | 2.74 → 2.45 |
| Mac | Mac | 2.58 → 2.27 | 2.91 → 2.64 |

Archived study `sample-points-in-decoded-rgb` · Report SHA-256 `fe5a3d46433be0cc331ab986926bac3c151872bc5ac6588f0b7faa34f609f98d`

## Maze corner

| Daily maze | Host | Peak score, previous → updated | Average best score, previous → updated | Open-room pairs |
| --- | --- | ---: | ---: | ---: |
| February 12 | Mac | 80 → 96 | 32.60 → 35.49 | 15 |
| May 16 | VPS Linux guest | 55 → 66 | 17.65 → 20.14 | 22 |
| August 6 | Mac | 80 → 80 | 23.04 → 25.15 | 15 |
| October 21 | VPS Linux guest | 91 → 91 | 27.49 → 30.07 | 12 |

The February example shows a downward step followed by a left turn. Both notebooks saw the same board and spent the same two units of charge. The first step appeared 400 ms after the first request in both runs. The second step appeared at 800 ms with the previous notebook and at 600 ms with the candidate. The six pictures come from separate runs and carry their original organizer frame hashes.

The two frozen notebooks played the September 7 maze sequentially on the Mac, from the same pictured opening layout and organizer seed. Each completed 600 game seconds and 2,999 decisions. The previous agent finished on floor 74 with 100 nutrients for 7,400 points. The updated agent finished on floor 78 with 106 nutrients for 8,268 points, an increase of 868 points (11.7%) on this maze. Each final score equaled the run’s highest displayed score. Neither agent ran out of battery or restarted.

The updated agent first reached or passed 7,400 at 572.0 game seconds. The previous agent reached it at 598.8 seconds. They took different routes after the first 94 matching arrow presses. The ten-minute result measures the two policies on a common starting maze. The February side-by-side isolates the timing of the same two moves.

Archived study `verify-two-step-routes-through-open-rooms` · Report SHA-256 `37ff5e088153a5d524664fb7168df44141b0d6fbef498b6acc4a7429ba1bb39f`

## Eight boards

The previous agent accepted the first route it found that cleared every tile. The update keeps that route and tries other complete routes that might bring larger groups together. If the alternatives score less or leave even one tile behind, it keeps the earlier win.

Both frozen notebooks cleared all eight previously unused boards in Simon Tatham’s Same Game. Total displayed points rose from **586 to 796**, a **35.8%** increase. Five boards improved and three tied. The independent referee checked all 334 previous and 304 updated clicks against the pictures, including the selected group before removal and the measured grid after gravity. It found zero invalid clicks. OCR of each final game screen independently agreed with the referee’s score calculation.

| Board | Previous points | Updated points |
| --- | ---: | ---: |
| 6 × 6 · 180011 | 6 | 16 |
| 7 × 6 · 180013 | 14 | 48 |
| 8 × 6 · 180029 | 32 | 122 |
| 8 × 7 · 180043 | 38 | 72 |
| 9 × 7 · 180059 | 45 | 87 |
| 10 × 8 · 180061 | 126 | 126 |
| 8 × 8 · 180073 | 102 | 102 |
| 9 × 9 · 180077 | 223 | 223 |

The 16.32-second square video shows the 48-tile board with the largest gain in this panel. It aligns the two real game recordings at matching decision frames and pauses on the updated agent’s group of 12 yellow tiles. That one removal scores (12 − 2)² = 100 points. The final game screens show 32 and 122. A second live comparison on the VPS Linux guest reproduced both scores and both full clears. The film is edited for viewing and does not measure real-time speed.

Archived study `prefer-larger-groups-in-verified-clears` · Report SHA-256 `876dadd73bc6f63a5821a9eb141b298c24648ac45e40cd5f79bcc0c830a4c5ba`

## Racing colors

Both hosts replayed two organizer recordings, each with 359 decisions, in chronological order. Each pair of calls ran in randomized order on the same JPEG. The seven output masks matched byte for byte on all 718 boards. The released and candidate agents selected the same action and parameters on every decision in three passes. The color timing covers the seven mask calculations on an already normalized board, using the original color operations as reference. The whole-decision timer includes JPEG processing and the choice of action.

| Timing host | Recording | Color masks, previous → new | Whole decision, previous → new |
| --- | --- | ---: | ---: |
| Mac | Mac course | 1.024 → 0.550 ms | 4.508 → 4.019 ms |
| Mac | Linux course | 1.066 → 0.585 ms | 4.786 → 4.231 ms |
| Linux VM | Mac course | 1.158 → 0.474 ms | 4.393 → 3.690 ms |
| Linux VM | Linux course | 1.142 → 0.468 ms | 4.383 → 3.701 ms |

Values are median thread CPU time. The LinkedIn figures round the two Linux color reductions of 59.09% and 59.02%, and whole-decision reductions of 16.00% and 15.56%.

In one-minute paired runs on the Mac and Linux VM, the two notebooks matched all 299 delivered decision-frame JPEGs, actions and pictured score readings on each host. Both reached 344. An additional Mac candidate run had 14 late replies, received 282 decisions, and peaked at 139. Across the successful matching pairs, median gateway round-trip time was 5.39 → 8.24 ms on the Mac and 9.12 → 8.37 ms on Linux. These figures include RPC and scheduling. Practice supplied the score on screen and no official raw competition score.

Archived study `classify-visible-colors-in-one-pass` · Report SHA-256 `503e48e44ccae42b618c715a45946765b118637be59e5557e8939736c7467c03`
