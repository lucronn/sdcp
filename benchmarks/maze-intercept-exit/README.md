# A tied flower catch from two different squares

## The ten-minute July result

The trial reached **4,266 points on floor 54**, up from **4,056 on floor 52**. The first 1,845 pictures and controls matched the previous player. On the next picture it stepped right, caught the same flower from above and collected a battery and two more flowers on floor 50. The previous player entered floor 51 with five charge. The trial entered with fourteen. On floor 52 the comparison was 11 and 20. [Watch the two runs on the same clock (13 seconds)](played.mp4) · [See the two original pickup pictures](played-catch.png)

The trial delivered **2,999 of 2,999** scheduled decisions, with all checked acknowledgements present and zero errors, refusals, drops or replacements. The pictured peak was 54 floors × 79 food. The previous peak was 52 × 78. The organizer’s local raw score was empty and its Parquet row was 0.0. These are the visible practice scores from the public July seed. April, September and both four-game circuits are separate selection checks. [Complete July comparison](mac-july.json) · [Original score pictures, controls and organizer output](mac-july)

Run `python played.py mac-july` to recheck the trial against its parent. To rebuild the video, extract [the 82 original game JPEGs](clip-originals.tar.xz) to a folder and run `python clip.py ../maze-flower-approach/mac-july mac-july FOLDER FOLDER replay.mp4` here with Pillow and FFmpeg. The renderer checks each picture against the two game ledgers and preserves the 0.2 game seconds between observations.

In the 4,056-point July game, six different moves brought both players to the same square. There the actual player went down, caught the flower and took five charge to floor 51. On the picture before that down arrow, an independently reconstructed three-turn intercept gives down and right the same model probability, 0.55025. Both could catch the flower if it next moved to the same tile. From the right-hand approach, an exit walk after that pickup would leave seven charge. The player had already collected 36 uncapped flowers worth ten charge each. [Check the two exits, probabilities and original pictures](opportunity.json) · [Parent game](../maze-flower-approach/mac-july.json)

The new frozen notebook limits the change to two or three charge with no positive stationary exit. A single local flower, identical best modeled chances and identical immediately catchable destinations are required. An adjacent resource, distinct chances or different capture opportunities preserve the old choice. It prices the ordinary empty movement and the charge from a possible pickup. The game still has to supply that pickup. [Participant patch](catch.patch) · [Eight focused cases](cases.py)

On the Mac the parent reproduced all 1,850 July controls through the award. The trial preserved 1,845 controls and first changed down to right on frame 7,384. The replay compares actual organizer pictures from the split with the older donor at frame 7,072. Both notebooks also preserved all 2,999 April controls and 2,997 September controls in the two recorded histories. The separate frozen participant passed eight focused and 76 existing Mac tests. [Parent replay](parent-replay.json) · [Trial replay](candidate-replay.json) · [Registered ten-minute ordinary game](https://github.com/lucronn/sdcp/issues/36#issuecomment-7861916856)

Run `python fork.py` to check the original board, the two modeled probabilities and both exit walks. Rebuild the separate notebook with the [shared builder](../racing-reserve/build.py), the [parent participant](../maze-flower-approach) and `--patch catch.patch`. Use the [runtime extractor](../maze-exact-reuse/selected-notebook/extract_runtime.py) on the actual host. Run `history.py` with its native runtime, organizer SDK directory, repository benchmarks directory and role. [Notebook identities](identity.json)

On Debian the notebook rebuilt to the same identity. Its eight focused tests and 53 existing tests passed. Both action histories and the floor-50 opportunity report matched the Mac files byte for byte. [Cross-host receipts](native.json) · [Original test output](native)

## April and the Linux circuit

The new notebook reproduced all 2,999 original game pictures and all 2,999 selected actions in April. Both finished at 352 points, floor 16 with 22 food. The April trial passed every delivery check. [Full April comparison](mac-april.json) · [Game pictures and organizer output](mac-april)

The ordinary Linux four-game run delivered 595 of 596 decisions. Racing, Cavebots and Asteroid Capitalist each delivered 149. The maze received 148. The right arrow on frame 512 took 181.896 ms to return and frame 516 went missing. The pictures and ledgers showed 169 racing points, 20 maze points, at least 29 seconds of Cavebots battle and 550 asteroid dollars. The notebook has yet to meet the clean Linux circuit requirement. [Linux score and missing turn](linux-circuit.json) · [Original circuit](linux-circuit)

The July peak also explains where the maze player ran out. On floor 54 it had two charge. The nearest flower and battery were each ten walking steps away, and the stairs were eleven. A stationary route to the stairs with one charge remaining required twelve at entry. The player stepped left twice and reached zero. [Both original room openings and the final HUD](last-room.json) · [Remeasure the board](last_room.py)

Those 148 Linux maze observations and all their actions also matched an earlier run with one renderer thread. On the same frame-512 JPEG the two right-arrow replies took 182 and 160 ms. The next decision arrived on frame 520 in both games. Two other Linux notebooks returned the same arrow in 39 and 53 ms and received frame 516. [Original frame](linux-frame-512.jpg) · [Four matched replies and their organizer acknowledgements](linux-frame-512.json)

## September qualification

The trial received all 2,999 decisions in ten game minutes. It reached floor 32 with 47 food, the same 1,504-point picture as the selected notebook. Their first 1,034 pictures and controls matched. On frame 4,140 the selected run missed a turn and the trial received it. July, April and September now all meet the dated practice score and delivery requirements. The Linux four-game run still has the single missing maze turn above. [Compare both full games](mac-september.json) · [Original September evidence](mac-september)

The Mac four-game check delivered all 596 turns with zero errors, refused or replaced actions, or drops. It recorded 169 racing points, 20 maze points, at least 29 seconds of Cavebots battle and 540 asteroid dollars. With 595 of 596 turns on Linux, I kept the existing selected notebook. [Mac circuit and receipts](mac-circuit.json) · [Original game evidence](mac-circuit)
