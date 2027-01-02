# Projecting clicks to delivery improved Kite Crossing

The original and refitted pointer heads compared on a new Kite Crossing seed. On the first Mac run, the original head scored 1 and the refit scored 0. The two arms missed 19 and 21 slots. The input receipts put the median click four frames after issuance. The chosen point fell behind its pictured target by delivery on 51/56 original and 41/43 refit corrections. In one missed click, the target moved 43 horizontal pixels from issuance to application. [First-pass timing audit](mac-aim-diagnosis.json) · [Review camera](mac-missed-source.jpg) · [Issuance camera](mac-missed-issuance.jpg) · [Application camera](mac-missed-application.jpg)

The timing branch kept save 15's original weights and current-camera check, then projected an accepted tracked target to the next organizer grid point. The three players ran at 20 Hz for 60 seconds per arm on Ubuntu with the original seeds and anonymous briefs. Sciara of Colors had an empty stock scoring entry. The control used JunoJS, which steers by mouse angle and fires automatically. [Exact arm receipts](ubuntu-exact.json) · [Timing arm receipts](ubuntu-projected.json)

| Game | Save 15 | Refit | Delivery projection | Missed slots in the same order |
| --- | ---: | ---: | ---: | --- |
| JunoJS | 1718 | 1718 | 1718 | 0 / 0 / 0 |
| Kite Crossing | 0 | 1 | 61 | 0 / 0 / 0 |

Kite Crossing starts spawning targets during page setup. Its frozen normalization reference is 60. The table uses the uncapped pictured Best counter.

The original camera and input audit matched the starting pictures on 2 of 2 games. The clean grid requirement passed for 2 of 2 games. JunoJS received 0 delivered pointer-head corrections. Kite Crossing confirmed 61 on-time projected clicks followed by a pictured increase in Best. [Score and delivery comparison](summary.json)

The highest readable JunoJS scores in the retained decision pictures were 1715 / 1715 / 1715 in arm order. [JunoJS score audit](summary.json)

The final camera reached Best 61 one grid step after the acknowledged click. The application camera shows Best 60. [Application camera](terminal-score-before.jpg) · [Final decision camera](terminal-score-after.jpg)

[Review camera](kite_crossing-combined-source.jpg) · [Issuance camera](kite_crossing-combined-issuance.jpg) · [Application camera](kite_crossing-combined-application.jpg) · [Pictured score](kite_crossing-combined-score.jpg) · [Input receipt](projected-click.json)
