# One step toward a nearby flower

The October player left a flower two steps away. The revised player allows one step toward it when the flower is beside the destination, a short intercept is possible and an immediate retreat would leave charge to spare. It sees the next picture before choosing another move. [Five-line change](route.patch)

On the original October picture the change turns the player up toward the flower. On the April and July pictures it keeps the prior stair directions. Both hosts built the same notebook, `aa171faf58e4a8ae5497fd7628613d049293b83b0d0091096d074f275fb5a1e8`. The Mac passed 366 tests and Linux passed 355. [Earlier choices](parent-junctions.json) · [Revised choices](candidate-junctions.json) · [Mac suite](mac-suite.txt) · [Linux suite](linux-suite.txt)

I also gave each complete notebook the original JPEG and its preceding action receipt in a fresh Linux process. The public participant callback returned **left → up** in October, **down → down** in April and **left → left** in July. This single-picture replay starts with empty player memory. [All six replies](linux-callbacks.json)

To reproduce those replies, run `python junctions.py --pack-snapshots snapshots` in this directory. For each notebook and snapshot, run `python ../../maze-flower-on-battery-route/current-notebook/route-only/opening.py play NOTEBOOK SOURCE OFFICIAL snapshots/october.tar` in the practice environment, substituting April or July as needed.

The revised player scored **2,200** on October 8, up from **1,980**. It caught the flower on floor 36, entered floor 37 with 18 charge and reproduced all 2,999 pictures and actions from the installed player's game. [October game](mac/october.tar.xz) · [The original fork](../qualification/october-flower.png)

On April 24 it reached floor 86 with six tenths of a second left and scored **10,320**. All 2,999 pictures and moves matched the earlier April winner. The opening screen was still settling when the first move went out. The date and floor-one walls match in frames 68 and 72 of both games. Both ten-minute games met their registered score and delivery targets. These are scores read from the game screen on two known practice boards. Independent qualification remains open. [April game](mac/april.tar.xz) · [Checked results](results.json) · [Registered targets](protocol.md)

On Linux the revised player answered **596/596** turns in the ordinary four-game circuit and **595/596** with profiling. All eight pictured game outcomes held. On maze frame 512 the same right arrow and JPEG took **64 ms** in the ordinary run and **184 ms** in the profiled run. The latter took 161 ms inside the player, including 68 ms on its calling thread. Frame 516 went by. The picture places the stairs at least 15 steps away, outside the new rule's adjacent-stairs condition. [Two circuits and four matched reply timings](linux-circuits.json) · [Original picture](../../maze-intercept-exit/linux-frame-512.jpg)

I recovered the exact 111 JPEGs the player had received up to the late move. A separate practice game supplied the last 26, matched by their original frame hashes. Starting with empty player memory, three Linux replays reproduced **all 128 actions**. At the measured move, reading the scene took a median **12.3 ms** of the player's **13.9 ms of CPU**. The stairs check took about **2 microseconds**. The median whole-player wall time on replay was 20.2 ms. The original live callback took 161 ms. [Three profiles](linux-prefix-profile.json) · [Checked medians](prefix-summary.json) · [Replay program](profile_replay.py)

Run `python prefix_check.py --asset maze-linux-frame512-inputs.tar.xz` in this directory to check every downloaded JPEG and the turn ledger against the original Linux game. [Download the pictures and turns](https://github.com/lucronn/sdcp/releases/download/maze-linux-frame512-inputs/maze-linux-frame512-inputs.tar.xz) · [Size and SHA-256](prefix-asset.json)

I then combined the same player with the exact board filter. On this recording it chose the same 128 controls using 28% less CPU on Mac and 38% less on Linux. [Paired timings and live runs](exact-reader/)
