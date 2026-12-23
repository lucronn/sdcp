# Reversi when part of the board is missing

The previous notebook won 56–8 with the whole board in view and skipped all 299 decisions when the camera hid the bottom and right edges. This trial looks for a fully visible capture line and waits for evidence of the opponent's move. It keeps unreadable squares unknown throughout play.

## Registered comparison

Use the original [fuyu77/reversi game](https://github.com/fuyu77/reversi) and organizer from the [previous study](../). Both entrants get the same anonymous brief, original camera, seed and 60-second clock. The toolbar notebook is the comparison player. The selected contest notebook is the source package used to rebuild the trial. Their separate identities are in [builds.json](builds.json).

Develop at 690 × 740, then run the frozen candidate at 934 × 668 and 662 × 915. Run both notebooks at each fresh size. For each of the three clipped screens, require at least eight distinct black placements, each supported by a pictured empty square, an unbroken line of white discs and a black disc at the far end. Confirm the black disc in the original camera after the click. Retain missing observations and any first move the camera can no longer justify. A partly visible board cannot establish a final score.

On the 1,000 × 900 board, replay all 299 original decisions through the candidate and play a fresh round at the same seed. Check the 56–8 finish. Verify four public-game recordings, the installed tests and both Kaggle save layouts. This study retains the existing two-independent-game requirement for the selected contest download.
