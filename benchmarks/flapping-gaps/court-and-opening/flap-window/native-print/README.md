# Reading the restart message at native size

On the 840 × 620 Ubuntu course, the flight notebook skipped every decision. The opening camera already said “Game Over!” and the instructions supplied R to restart. Reducing the full picture to 800 pixels made that label unreadable to the participant. Its existing reader recognized the same letters in the original 840-pixel image. On the 860 × 640 course, both sizes worked. [Original Ubuntu runs](../ubuntu.json)

The revision gives a still picture one native-size terminal-text check if its normal read fails and the instructions specify a restart key. A failed lookup cannot issue a key. The acceptance test is to restart from the original Ubuntu opening, pass at least three gates in one life on that seed and preserve the four-point March 11 result. Replay the earlier Mac cameras through the actual notebook and report all differences. [Participant](flap_flight.py) · [Regression tests](test_native_retry.py)
