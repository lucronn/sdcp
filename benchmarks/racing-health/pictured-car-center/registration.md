# Does reading the car's visible edges improve steering?

The old racer read a 16-row car one row higher in the Linux picture. A one-variable replay showed this vertical error changed the command. The trial keeps the same planner and refines the car's vertical center only when a majority of five central columns supports a complete 16-row band.

Both notebooks are frozen before play. The current notebook starts with SHA-256 `857bc765`. The trial starts with `492a6979`. [Full hashes](builds.json) · [Exact reader change](planner.patch)

Play F (223607), E (173205), K (360555), L (412311) and two previously unused roads M (435889) and N (458258) for two minutes each. Play stock for 30 seconds. The first role in this order F, E, K, L, M, N, stock is trial, release, release, trial, trial, release, release. Keep the original Linux attempts and all pictures and controls.

Select only if the trial has fewer crashes and a higher best on F, no extra crash or lower best on E, K, L or stock, no extra crash on either unused road, and no loss in their combined best. All fourteen runs must receive every scheduled decision. A qualifying racer must also pass installed tests, both submission layouts, and three other stock games. Scores are read from the pictured HUD and printed cards.

Before the paired games, the full test suite found the first draft sampled outside the car reader's lower-half panel. Six positions of the same edge fixture failed. I cancelled the initial workflow while every game step was pending, kept the same courses and thresholds, and restricted the measurement to the original search panel. The discarded notebook began with 553cd9b6. [Initial hosted run](https://github.com/lucronn/sdcp/actions/runs/51264365199)

## Separate F timing check

The first Linux trial on F missed the decision at frame 8 and produced 598 controls. Its score was 478 with two crashes. The release produced all 599, scored 575 and crashed once. Keep both first attempts in the selection. Run exactly one further F pair with the same notebooks, seed, duration and order. Report both clocks, scores and crashes separately, regardless of the outcome.
