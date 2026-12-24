# Check each road move once for all pictured lanes at a search depth

The February replay spent 0.94 seconds in the road planner under cProfile. The player evaluated 516,662 swept clearances across that game's decisions. The next trial keeps the same learned color reader, pictured lane spans, measured speeds, movement policy and route tie-breaking. Calculate the margins for the reachable grid positions together for each step of the road search. Keep the scalar implementation when native evaluation is unavailable.

Before testing, freeze the control, the three original cameras and the color-column trial from the parent directory. Compare every independently reproduced move and board against the control, and every returned batch of margins against the scalar calculation. Measure four alternating fresh-process pairs and require at least 15% less CPU per course with at most 5% regression at the 95th percentile on each course on Mac and on Ubuntu. Keep the individual host outcomes.

If those pass, play the changed notebook on the fresh course 2031-09-05 using the previously registered seed, comparing all photos, moves and the visible ending with the existing control, then run the standard 30-second four-game circuit. The longer organizer benchmark runs separately on the selected production notebook.
