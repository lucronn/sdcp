# Which pixels count as a racing obstacle?

On road 601194, two native cameras showed detached orange marks in slightly different places. The previous notebook steered left in one race and up in the other. Five blue pixels changed another decision ten seconds later. Both cars finished at 672. [Original steering comparison](../shorter-sideways-driver/#why-the-eighth-race-steered-differently) · [Development issue](https://github.com/lucronn/sdcp/issues/178)

The experimental notebook keeps a pixel in the planner's obstacle and refill maps if it belongs to a solid three-by-three square. This removes narrow specks and preserves rectangles at least three pixels wide and high. The camera still measures the car, health and scrolling in the ordinary way. The filter sees only the measured color maps. [Participant change](planner.patch) · [Notebook identities](builds.json)

First compare the old and new decisions on the two independent edge changes and on nine original recordings covering eight familiar courses. Measure the full decision on identical pictures in alternating baseline and trial order. If either independent edge decision agrees across both recordings, drive all eight roads head-to-head on Ubuntu against the previous two-tick notebook. A pair needs 599 replies per driver, 2,396 received pictures, accepted steering and a full two-minute clock. Keep every original and allow one repeat for an incomplete pair. Compare pictured best-life scores, crashes and CPU separately. The existing release criteria still apply.

The three-by-three rule made the same choice on both cameras at 13.00 and 23.80 seconds. Both notebooks still receive the same original queued controls during this offline comparison. The candidate passed 765 installed tests and built six native helpers. [Paired pictures and plans](edge-probes.json) · [Source package](package.json)

## Isolating the first new crash on road 242189

With both maps filtered, a previously clean 654-point race crashed at 20.40 seconds with 104 points and reached 547 on its next life. Both cameras and all earlier controls agreed when the first different reply arrived at 14.60 seconds. On that picture, filtering obstacles alone reproduced the new steering. Filtering refills alone kept the original steering. On the earlier 672-point recordings, filtering obstacles alone resolved the 13.00-second decision. Filtering refills alone resolved the 23.80-second decision. [All four settings on identical inputs](separate-maps.json)

Freeze two separate notebooks, one filtering obstacles and one filtering refills. Compare each against a new two-tick control in a two-minute native race on 242189. Keep all four original drives. An incomplete pair gets one repeat. Measure the first different control, first crash, score on that life and best full-race score before attributing a race outcome to either map. [Obstacle-only notebook](obstacles/builds.json) · [Refill-only notebook](refills/builds.json)
