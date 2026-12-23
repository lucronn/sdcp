# Can the camera recognize both refills before the car turns?

The screen test found **five decisions under the existing allowance** among **4,792** in the eight prior Off Line races. All five were on road 563074, across the two approaches where the native practice experiment collected two refills. They occurred at 42.60, 42.80, 86.60, 86.80 and 87.00 seconds. The other seven roads contained visible pairs, but none passed all the checks. These are archived decisions; the [paired native drives](../refill-reach/) establish the pickup and score results on the original road. [Full screen measurements](exposures.json) · [Development issue](https://github.com/lucronn/sdcp/issues/172)

The test looks for two compact blue shapes with solid four-by-four centers. Their horizontal extents must intersect, both must be outside reach from the stripe, and their separation must permit two contacts close together. It matches the leading square's movement against the previous camera and checks that at least two orange marks support the measured scroll. A newly entering square may appear at the top. It then checks the car's queued moves, the old trip allowance, visible orange pixels, and a route to the second square that also crosses the first within its budget. The first contact must come no more than four ticks before the second. The screen counts 90 matching pair observations before checking the budget and path.

At **42.60 seconds** the route reached the first square after eight off-stripe ticks against a budget of nine. At **43.00 seconds**, the comparable trip needed six off-stripe ticks and only three remained in the budget, so the screen rejected it. At **43.20 seconds**, it found no clear route. The planner still needs to refresh the picture as it steers and meet the real callback deadline. Independent new roads will test transfer.

The nine-tick figure comes from the car pictured when the request starts. The five qualifiers compare that figure to costs **after** the four already accepted inputs. Charging those inputs as well leaves **three** qualifying decisions, all on the second life. On the first successful trip four off-stripe ticks were already committed before the eight controllable off-stripe ticks to the first refill. Its 12 observed off-stripe ticks exceeded the driver's nine-tick estimate. The native outcome shows that the estimate can be too conservative. A planner needs to account for the queue and calibrate the fill estimate separately. [Both reserve counts](exposures.json)

Recomputing the cheapest route to the second square on every new picture reproduced **nine of the ten** accepted replies from the two successful trips. At 43.20 seconds on the first trip it would wait twice instead of steering right and lose its predicted first pickup. Computing the route once from the opening picture and checking the remaining moves against each refreshed camera reproduced **all ten** replies. Both projected square contacts persisted and every remaining footprint stayed clear. On the second trip the first projection started at edge contact. Later cameras showed positive overlap. This is a replay of actual input packets; a live generalized entrant still has to reproduce the result. [Every refreshed decision](replanned.json) · [Checks for the retained route](replan.py)

The first camera could not show the whole return, even along the shortest possible path. At the second contact each car needed at least seven horizontal ticks to reach the stripe. An 18-pixel car footprint on the last tick would extend **46 pixels above** the first camera on life one and **49 pixels above** it on life two. The road was scrolling faster than a down key could move the car. In the actual drives, the cars returned in **seven and nine ticks**. Across all 16 landed return ticks, the camera available to the reply that supplied the key showed the entire footprint clear of orange. This gives the general rule a testable design. It can use updated pictures to verify the return as the road comes into view. [Original and refreshed footprints](return-cameras.json) · [Camera checker](return_cameras.py)

## Reproduce the archive screen

Use the eight selected-driver captures from the [before-the-descent release](https://github.com/lucronn/sdcp/releases/tag/racing-before-the-descent). Extract each descent1 through descent8 bundle into `roads/descent1` through `roads/descent8` under the recordings directory. Extract the complete repeat of descent6 into `repeat/descent6`. The [notebook reconstruction](../refill-reach/verify.py) produces the verified, compiled participant at `pins/control/player`. Supply the same matching organizer kit. From this directory run the following.

```sh
python pair_exposure.py /path/to/recordings ../refill-reach /path/to/pins/control/player /path/to/organizer-kit exposures.json --check
```

To reproduce the return-camera measurements, use the output directory from the [five-race replay](../refill-reach/verify.py).

```sh
python return_cameras.py /path/to/refill-rebuild ../refill-reach /path/to/pins/control/player /path/to/organizer-kit return-cameras.json --check
python replan.py /path/to/refill-rebuild ../refill-reach /path/to/pins/control/player /path/to/organizer-kit replanned.json --check
```
