# Recovering the second Reversi decision

On four cold Ubuntu starts, the first picture took 225–253 ms to return. All four runs missed frame eight. The acquisition code recalculated the same RGB average in both directions and recomputed a color mask for each candidate grid origin.

This revision calculates the mean brightness and color mask once per opening picture and reuses them across grid directions and candidate origins. The test preserves the mean-channel comparisons, including values on the original threshold.

Run two fresh 60-second games on each of the same row- and column-clipped Ubuntu views. Require each first callback to finish in under 180 ms and all 299 scheduled decisions to arrive without input or participant errors. Require the same distinct black placements and last visible discs. Separately replay the candidate on each earlier set of identical inputs and verify both saves, all installed tests and the four public game controls.
