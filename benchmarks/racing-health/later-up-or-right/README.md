# One steering decision on each of two losing roads

On 629503 the first 50 ms delay left the release at 661 points and the wider driver at 360. After giving them the same opening press, their next different decision came at 17.40 seconds. The release moved up on the last tick of its turn. The wider driver continued right. On 724794 the release finished clean with 671 points. The wider driver scored 270 and crashed twice. Their first disagreement came at 2.80 seconds, when the wider driver delayed one left press by one tick. [Earlier timing experiment](../delayed-right-tick) · [Original 21-road comparison](../keep-turn-direction)

## Native results

Giving the release the wider driver's right press on 629503 raised its score from 661 to 670. Giving the wider driver the release's up press kept its camera identical to the released run for the next 576 frames, or 28.8 seconds. It still crashed at 57.10 seconds and scored 360. Its next different decision came at 46.00 seconds. On 724794 the first left-press exchange changed neither score nor crash time. The next different decision came at 27.60 seconds. [Time and pixels of the next disagreement](aftermath.json)

| Road | Driver | Normal score | Exchanged score | Normal crashes | Exchanged crashes | First life, normal | First life, exchanged |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| 629503 | Released | 661 | 670 | 0 | 0 | Entire 120 s | Entire 120 s |
| 629503 | Wider | 360 | 360 | 1 | 1 | 57.10 s | 57.10 s |
| 724794 | Released | 671 | 671 | 0 | 0 | Entire 120 s | Entire 120 s |
| 724794 | Wider | 270 | 270 | 2 | 2 | 35.85 s | 35.85 s |

| Road | Driver given the other reply | Later decisions matching the donor | Later pictures matching the donor |
| --- | --- | ---: | ---: |
| 629503 | Released | 252 / 512 | 8 / 2,048 |
| 629503 | Wider | 289 / 512 | 576 / 2,048 |
| 724794 | Released | 307 / 585 | 502 / 2,340 |
| 724794 | Wider | 307 / 585 | 502 / 2,340 |

All 8 original runs are retained. A complete run delivered 599 decisions and 2,396 pictures. Every original run met that clock.

[24-second comparison](one-turn.mp4) · [Displayed scores and clocks](results.json) · [Programs after the exchange](aftermath.json) · [Projected paths and actual stripe colors](paths.json) · [Original cameras and key receipts](https://github.com/lucronn/sdcp/releases/tag/racing-later-turn-records)

## Registered comparison

Run both drivers unchanged on both roads. Run them again with only the named decision exchanged. Each driver keeps its own opening and chooses every move after the exchange. Alternate the running order. Check the original camera, accepted reply and each applied key at the intervention. Require the full two-minute clock of 599 decisions and 2,396 delivered camera frames. Both unmodified runs must match their original histories. An exchanged run must match its own original history up to the first possible effect.

Keep every recording and allow one paired repeat for an incomplete clock. Compare each first life, crash count and best score shown in the game. Check how many subsequent inputs and pictures match the driver that supplied the exchanged reply. [Registered cameras and keys](choices.json) · [Frozen notebooks](builds.json)
