# Can I spot a turn before the next decision?

On the earlier [flight recordings](../protocol.md), refining the cockpit position still left large errors at 0.58 seconds. On G and H I counted 68 revised predictions that missed by over 25 pixels at that distance. In 64 of them the vertical error was larger. I used this breakdown to choose the next experiment.

## Four observations and one short memory

The [first tracker](../motion.patch) reads two pictures 0.1 seconds apart. The next pair arrives 0.2 seconds later. Remembering two positions from the preceding decision gives four samples at even intervals. No additional pictures are requested or decoded. Each pilot owns one record. The next step consumes it, even when no target is visible.

I check the clock, preceding action and direction. All three horizontal steps need to be 12–18 pixels left. The vertical steps can be at most 35 pixels in either direction. The middle one must be within five of the average of the two outer steps. This reduces the chance of jumping to a different ship. It cannot prove identity.

I tested several amounts of correction on D. For a vertical step change of 2–10 pixels, the trial adds eight times the change in step size, minus the last vertical step. It applies this shift to the four vertical coordinates of the longest lead. Everything else follows the earlier tracker. [Player change](turn.patch) · [Guards](test_flight_turn.py)

## Calibration and checks

On D the new player changed 52 of 424 replies. I could measure the same cockpit 0.58 seconds later on 112 paths, including 27 changes. Median error fell from 13.63 to 9.14 pixels and the number within 15 pixels went from 59 to 72. I tuned on this camera. [Measurements](d.json) · [1,052 installed tests](package.json)

Freeze the package, tests and [reader](check_turn.py) before measuring this correction on G or H. Those recordings informed the experiment. Use the original pilot’s cameras from the [two fresh courses](https://github.com/lucronn/sdcp/actions/runs/52118919550) I and J for a separate check. They are already running for the fractional trial. Use all measurable long leads on each recording, including unchanged predictions. Replay all 424 original commands and require the turn correction to change only vertical coordinates on an existing 0.58-second forecast. Check G and H against the endpoints already published. Count the first pointer position per sequence.

On **each** of G, H, I and J require at least 60 readable long leads, at least 10 changed, median error down 10% or better, 90th percentile at most 5% higher and at least as many predictions within 15 pixels. If a recording misses any condition, stop after the four comparisons and keep the current selection. If they all pass, register new games before testing cash. A closer estimate on old pictures cannot establish a score change.
