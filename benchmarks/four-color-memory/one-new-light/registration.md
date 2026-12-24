# Can a player remember the part the game stops showing?

The selected notebook started an independently authored Simon game and stayed at Level 1 for 30 seconds. The player under test learns four pad locations and their idle colors from the opening camera. Each distinct new flash adds one pad to its memory. An accepted click and visible feedback at that pad must precede the next answer.

The development board used GgauravJ05's game at 760 × 720. The two comparisons below have not been played in this study. The exact notebooks and source changes are in [builds.json](builds.json) and [player.patch](player.patch). The upstream game revisions, archive digests, neutral instructions and viewport sizes are in [stage_game.py](stage_game.py). Both programs get the same investigator-written goal describing the one-new-color rule. Each receives the organizer camera, controls and action receipts. Neither gets game identity, level text as data, seed or game state.

| Board | Author | Viewport | Practice date and seed salt | First entrant |
| --- | --- | --- | --- | --- |
| Fresh | GgauravJ05 | 860 × 740 | 2027-01-17, four-pads-january | Trial |
| Transfer | Rohinsai4529 | 840 × 720 | 2027-02-13, four-pads-february | Release |

Play 30 game seconds each. Require identical opening pictures within each pair, 149 answered decisions and 596 consecutive delivered frames per run. On each board the trial must correctly finish at least three rounds. Verify every completed sequence against the photographed new cue, actual accepted click locations and sustained next-level heading. Report any wrong answer, ambiguous read or incomplete clock. Run the revised player on the earlier full-sequence wheel (board E, one minute) and compare camera, controls and final counter with the selected notebook. The experiments take place in public practice on a Mac.
