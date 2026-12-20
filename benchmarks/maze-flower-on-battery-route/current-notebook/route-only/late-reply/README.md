# Where did the last four July turns go?

The timed repeat reached floor 54 and **4,320 points**. It answered **2,971 of 2,999** turns. All 28 missing turns fell between 5:25.2 and 5:36.0. At 9:58 the two runs were looking at different pictures and returned different controls, so the original 786 ms down-arrow delay remains unexplained. Across the 1,625 shared pictures, the two runs always returned the same control. [Results](results.json) · [Timed game and original input pictures](profiled.tar.xz)

The slowest reply in the repeat took **1,579 ms** at 5:34.4 and was followed by eight missing turns. The gateway spent **1,454 ms** preparing the request before sending it. The player spent **1.49 ms** choosing Left. The gateway thread used 196 ms of CPU during preparation. Its clocks measure that difference, but cannot identify which other work occupied the machine. [Per-turn clocks and next acknowledgement](results.json)

At 9:58 in the first ten-minute game, the corrected player pressed Down. The organizer took 786 ms to return the reply. By the time it asked for the next decision, four scheduled turns had passed. The original game has the round-trip time and acknowledgement. The profiled repeat records when the gateway prepared its request, when the notebook entered and left the player callback, and when the gateway received the reply. [First game](../mac/2026-07-23-trial.tar.xz) · [Registered experiment](protocol.md)

The repeat saves the input pictured around 9:58 and the input with the longest round trip. It writes those extra JPEGs after play. The verifier checks them against the turn hashes, reads the score picture, and joins every participant timing record to its gateway turn and organizer output. The comparison at 9:58 requires identical input bytes and the same returned control. [Runner](run.py) · [Verifier](check.py)

From this directory, run `python check.py` with Pillow and Polars to reproduce the published numbers from the retained games.
