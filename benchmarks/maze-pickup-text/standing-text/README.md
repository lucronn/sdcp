# Reading the floor while the player stands still

![The first reader changes the outlined tile to a wall while the revised reader keeps it as floor. Three original pictures show the game before the pickup message, during it and after a step.](floor-under-text.png)

On floor 7 the game drew pickup text across a floor tile. Waiting kept the message on screen. The first reader remembered the floor for eight decisions, then reported a wall for another five. I removed that expiry. The reader still compares the visible surface and the new lettering on every turn. A changed surface, room, viewport or broken input receipt abandons the old reading. [Two-line change](persistent.patch) · [Guard tests](../test_standing.py)

I played the same diagnostic with both notebooks. The input held the player beside the stairs, then took one legal step within the room. Both notebooks received the same pictures and the same diagnostic controls through the message. The revised participant and the practice observer read floor for all 13 covered decisions. On frame 1684 the message cleared. Every pixel in the tile matched frame 1628. The Linux observer independently produced the same readings on 18 observations around the pickup, drawn from eight distinct JPEGs. [Original participant responses](participant.jsonl) · [Linux replay](native-persistent.json) · [Independent comparison](../check_standing.py)

The stationary run checks the reader. The two-minute March and June runs use the participant's own controls for the score comparison.

On both dated layouts every one of the 599 pictures and moves matched the first version. The revised notebook reached **384** on the March score display and **312** in June. It is selected on the Mac and Linux VM with SHA-256 `737ee545c6dc5272abd89ac6850a7399392747ac582cd72fbadef54673aed06e`. The project suites passed 335 tests on Mac and 275 on Linux. [Score and picture checks](results.json) · [Project suites](suites.json)

In a fresh 45-second maze game on each machine, each reader verified the same covered floor tile on two turns. Both games reached 55 points. The Mac received all 224 scheduled turns. The Linux VM received 223, missing frame 8. Across a separate 15 seconds in each of the four practice games, the Mac received all 296 scheduled turns. [Installed game records](installed.json)

Run `python benchmarks/maze-pickup-text/test_standing.py`, `python benchmarks/maze-pickup-text/check_standing.py`, and `python benchmarks/maze-pickup-text/check_standing.py --installed` from the repository root with Pillow installed.
