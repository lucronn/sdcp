# Timing the lane motion reader

On the original May win, the faster five-bay notebook called its lane-motion reader 2,313 times. The reader accounted for 2.55 of 9.93 seconds in a profiler run. Each call compares the same two strips at dozens of offsets. I will test comparing packed bits while retaining the visible areas, exact shift scores and tie order.

The comparison uses the five-bay notebook `72eac410` and its own first May, July and August cameras. Require the same move on every original turn and the same displacement or unknown on every observed motion call. Time the complete decision in five alternating fresh-process pairs per game. The target is at least 15% less decision CPU in each game. Its 95th percentile may rise by at most 5%. Time spent in the profiler is excluded from these measurements.
