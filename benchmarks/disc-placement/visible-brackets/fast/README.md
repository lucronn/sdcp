# Recovering the second Reversi decision

On four cold Ubuntu starts, the first picture took 225–253 ms to return. All four runs missed frame eight. The acquisition code recalculated the same RGB average in both directions and recomputed a color mask for each candidate grid origin.

This revision calculates the mean brightness and color mask once per opening picture and reuses them across grid directions and candidate origins. The test preserves the mean-channel comparisons, including values on the original threshold.

Run two fresh 60-second games on each of the same row- and column-clipped Ubuntu views. Require each first callback to finish in under 180 ms and all 299 scheduled decisions to arrive without input or participant errors. Require the same distinct black placements and last visible discs. Separately replay the candidate on each earlier set of identical inputs and verify both saves, all installed tests and the four public game controls.

On a Mac, twelve alternating timing pairs on each original opening reduced grid acquisition from 24.8 to 2.9 ms, 39.5 to 4.8 ms and 33.7 to 3.9 ms. The 135 distinct original images yielded identical board readings. The complete participant reproduced all 1,790 archived Reversi actions and 1,046 public-game actions. [Acquisition timings](mac-acquisition.json) · [Same-input records](same-inputs.json) · [Public games](public-controls.json)

On the native column view, first replies fell from 225–228 ms to 109 ms and both complete clocks recovered. The row view fell from 250–253 ms to 146–147 ms but lost frame eight again. All four final JPEGs and all black placements matched. [Native clocks and outcomes](linux-openings.json) · [Full recordings](hosted-archives.json) · [Both save layouts](ubuntu-saves.json)
