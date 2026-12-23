# Reversi when part of the board is missing

The previous notebook won 56–8 with the whole board in view and skipped all 299 decisions when the camera hid the bottom and right edges. This trial looks for a fully visible capture line and waits for evidence of the opponent's move. It keeps unreadable squares unknown throughout play.

## Original narrow camera

The revised player placed **21 black discs** on the 690 × 740 board. The previous full-board reader placed none. All 21 clicks had a photographed empty target, a complete line of white discs ending at a black disc, and a later frame showing the capture. The auditor also found a visible white reply before each of the next 20 clicks. At the end it could see 30 black discs, nine white and ten empty squares. None of those ten squares had a complete visible bracket. Fifteen square centers were off-screen. [Watch both notebooks](visible-captures.mp4) · [Every photographed bracket](narrow-trial.json) · [Previous reader](narrow-toolbar.json)

With a full view, the candidate won 56–8 and returned all 299 scheduled decisions. Replaying the earlier 1,196 camera frames through the rebuilt candidate matched all 299 of the previous player's actions. The candidate also reproduced 1,046 recorded decisions across the four public practice games. [Fresh full-window game](wide-trial.json) · [Same-input comparison](wide-replay.json) · [Public games](public-controls.json) · [Download the cameras and frozen notebook](https://github.com/lucronn/sdcp/releases/tag/reversi-visible-brackets)

The source package passed 763 installed tests on both Mac and Ubuntu. Both supported Kaggle mount layouts wrote the expected two-column placeholder file. [Ubuntu tests](ubuntu-installed-tests.txt) · [Save records](ubuntu-saves.json)

## Registered comparison

Use the original [fuyu77/reversi game](https://github.com/fuyu77/reversi) and organizer from the [previous study](../). Both entrants get the same anonymous brief, original camera, seed and 60-second clock. The toolbar notebook is the comparison player. The selected contest notebook is the source package used to rebuild the trial. Their separate identities are in [builds.json](builds.json).

Develop at 690 × 740, then run the frozen candidate at 934 × 668 and 662 × 915. Run both notebooks at each fresh size. For each of the three clipped screens, require at least eight distinct black placements, each supported by a pictured empty square, an unbroken line of white discs and a black disc at the far end. Confirm the black disc in the original camera after the click. Retain missing observations and any first move the camera can no longer justify. A partly visible board cannot establish a final score.

On the 1,000 × 900 board, replay all 299 original decisions through the candidate and play a fresh round at the same seed. Check the 56–8 finish. Verify four public-game recordings, the installed tests and both Kaggle save layouts. This study retains the existing two-independent-game requirement for the selected contest download.
