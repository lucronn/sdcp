# A crossing 0.6 seconds before the ship was lost

The [finer aim trial](../tracking/README.md) lost its first ship at 13.8 seconds on course I. At 13.2 seconds the green ship was moving down. A red ship was moving left and down across its path. SDCP checked the way ahead using the red pixels in the current picture. I tested whether accounting for movement would give it time to steer.

## What the detector uses

The observer takes the green ship position and red wing mask that SDCP reads on the 200-pixel-wide picture. It looks for two aligned red wings or a connected red silhouette during a flash. It requires a unique match in both directions between two decisions 0.2 seconds apart. A candidate must move left by 2.5 to 5 pixels and vertically by at most eight. I restrict the check to nearby ships.

I use the [measured response to held keys](../approach/positions.json) to estimate where my ship will be in 0.2 seconds. Then I apply the proposed keys. I check separation 0.3, 0.4 and 0.5 seconds ahead. An alert requires a projected gap of eight pixels or less, closing by six or more. It also requires an alternative direction inside the playfield with at least ten pixels of clearance and at least four more than the original. The comparison freezes the same red ships at their last positions. The earlier pilot uses a different steering rule. [Two forecasts](route.py) · [Playback and loss matching](measure.py)

I count alerts eight or twelve frames before a confirmed reserve drop. That leaves 0.4–0.6 seconds before the pictured loss. I count each loss once even if both decisions signal. I keep every alert in the cost. A loss can come from a different obstacle. An alternative on an old picture gives no evidence that the pilot would survive.

## Two diagnostic cameras

On I at 13.2 s, moving the red ship in the forecast reduced the projected gap enough to signal a turn. The forecast put the ships **7.6 pixels apart** if I held Down and **16.1 apart** if I added Left. The detector signaled again at 13.4 s. I chose this camera after seeing the loss. Of seven alerts, six came before four of its eight losses. On D there were six alerts. All missed its three losses. [I, trial pilot](i-trial.json) · [D, original pilot](d-selected.json)

## Check against the selected player

I will use the original flights G, H, I and J. I already know their losses. Freeze the code and thresholds before measuring warnings against those losses. Verify the four archives, 424 original commands per flight, 1,696 camera frames and 423 following receipts each. Exclude uncertain hulls, stale or incompatible inputs and unverified movement. Every matched target must use the same current and earlier pictures in both estimates.

Require all four of the following to justify a separate installed pilot and new games.

- Signal before at least a quarter of the combined confirmed losses.
- Signal before losses on at least two of the four flights.
- Cover more distinct losses than the comparison using stationary red ships.
- Flag at most 2.5% of eligible turns.

If the forecast misses a condition I will publish the recorded comparison and stop. If it clears them, I will install a trial and register a separate paired test of survival and game cash before play.
