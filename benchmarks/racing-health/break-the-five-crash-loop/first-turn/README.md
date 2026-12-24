# Eleven pixels and one turn

On road 523103 the selected notebook on the Mac scored 666 without crashing. On Ubuntu it crashed five times, each time at 114 points, and earned 635 points across all six lives. Both cameras showed the same road opening. The first 98 requests matched. At 19.80 seconds, Ubuntu asked for two ticks left and the Mac asked for four right.

In offline replay, swapping only eleven pixels from one recorded car to the other reversed both choices. Swapping every other pixel while retaining those eleven kept both choices. The driver's car-fill reader counted 66 of 143 filled pixels on Ubuntu and 77 on the Mac. [Frozen comparison of the two cameras](camera-exchange.json)

## Live result

The control reproduced all five 114-point crashes and finished its last life at 65. The single right turn let the Ubuntu car finish its first life at 670. Across the whole two-minute race the totals were 635 and 670. All 599 independent decisions replayed on each camera. The normal driver differed from the second entrant at exactly the registered turn. The game accepted four right ticks beginning at frame 400. [Native results](measured-turn.json) · [Both notebooks](builds.json) · [Scorecard](scorecards.png)

## A less abrupt health reading

In the disputed row, Ubuntu measured RGB (22, 59, 102) and the Mac measured (23, 62, 106). The selected blue detector requires blue minus red to exceed 80. Those two rows measured 80 and 83. The binary health estimates were 46.2% and 53.8%.

I measured fractional coverage inside the same 11-by-13 car patch. Each column uses its own photographed dark top pixel and blue bottom pixel as endpoints. The calculated values were 49.17% and 49.35%. With only the reported fill value replaced in the recorded decision, both histories chose the four right ticks. This is a two-picture replay check. The live 670-point race tested the resulting move once. [Estimator](fractional_fill.py) · [Exact reads and actions](fractional-fill.json) · [Magnified row](eleven-pixels.png)

## Registered live diagnostic

Play the selected notebook and an independent notebook with one changed reply on Ubuntu. Only at frame 396 on the exact originally observed Ubuntu picture, replace the selected left turn with the four right ticks from the Mac. The ordinary planner handles every later camera. Match all earlier requests, the camera through the scheduled change and the actual keys accepted by the game. Require 599 replies and 2,396 camera frames per two-minute race. Preserve incomplete attempts and allow one repeat per affected case. Compare the first crash clock, visible first-life points, later lives and crash count. [Frozen move](choices.json) · [Entrant identities](builds.json)
