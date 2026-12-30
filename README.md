# SDCP · Semantic Draw Call Projection

SDCP measures the rendered screen on the machine running the application. An agent can ask what changed in a selected area or use those measurements to choose its next move.

**It can catch changes between screenshots.** In a Linux editor recording, a word changed twice and returned to its original appearance both times. The first and last screenshots are identical. SDCP watched the selected area and sent four frame numbers and zero image bytes. Its counts matched an independent pixel check on all 264 recorded areas I tested across editors and games. [Scrub the editor recording](https://lucronn.github.io/sdcp/change-history/) · [Guest code and measurements](benchmarks/desktop-demos/count-selected-returns/)

**The same GPT can answer sooner.** I gave it the same nine driving decisions in two formats. With screenshots it returned a legal move within 1.5 seconds **2 of 9** times. With measurements of the car, lane and obstacles it made the deadline **7 of 9** times. Median reply time fell from **2.12 to 1.19 seconds**. Each approach won two of four paired live races. [Inspect the nine turns](https://lucronn.github.io/sdcp/road-test/?sample=fresh#turn-9) · [All nine comparisons and eight live races](benchmarks/held-out-racing/)

**Inside the screen reader.** I changed one C function and ran the same game and desktop pixels through it. The reader used 35–45% less CPU on the three game recordings. Each of its 1,047 outlines matched the full reference. The whole player saved 2–3% on Ubuntu. [Watch the old and new output](https://lucronn.github.io/sdcp/#replay-07044ec55b789291) · [Timings, source and the editor result that missed its target](benchmarks/unfamiliar-paddle/changed-outlines/shared-reader/)

[Open the progress tracker](https://lucronn.github.io/sdcp/) · [Watch a demo](https://lucronn.github.io/sdcp/#demos) · [Latest milestone](https://lucronn.github.io/sdcp/#latest) · [Latest replay](https://lucronn.github.io/sdcp/#latest-replay) · [Browse all replays](https://lucronn.github.io/sdcp/#replays) · [Follow milestone updates (Atom)](https://github.com/lucronn/sdcp/commits/main/PROGRESS.md.atom)

[Watch one contest notebook play all four public games](https://lucronn.github.io/sdcp/#milestone-one-notebook-four-public-games) · [Download the selected contest notebook](https://github.com/lucronn/sdcp/releases/download/bar-redraw/sdcp-contest.ipynb) · [Current release qualification](benchmarks/falling-blocks/bar-redraw/qualification.md) · [Previous build on two Linux machines](benchmarks/maze-reserves/harvest-step/stock-clock/) · [Notebook releases](https://github.com/lucronn/sdcp/releases)

**What changes if I tap Space?** A small vision model trained on sixteen games cut screen prediction error by 34% on twelve others compared with repeating the last motion. Telling it the next move made the average error 0.9% worse. [Compare forecasts and outcomes](benchmarks/round-entry/press-forecast/README.md) · [Train in Colab](https://colab.research.google.com/github/lucronn/sdcp/blob/main/benchmarks/round-entry/press-forecast/train.ipynb)

**Kaggle practice, revision 38.** SDCP can start a game before it understands how to restart it. Correct openings went from **2 to 10 out of 16** fresh instructions. In LIFTUP the old player stayed on the title screen. The new one got as far as GAME OVER. Both scored zero. [Watch the two players at half speed](https://lucronn.github.io/sdcp/#replay-ba90fc24d4376994) · [Check both games and all instructions](benchmarks/round-entry/single-opening/README.md)

**Kaggle practice, revision 37.** SDCP understood **4 of 16** new ways to say “play again,” up from 3. Both players scored zero on two new practice games. In TPUNCH, changing just the instruction for restarting after a loss got SDCP to press Space on its very first turn. [See the comparison](benchmarks/round-entry/round-roles/comparison.png) · [Check the first turn](benchmarks/round-entry/round-roles/README.md#why-the-first-tap-never-happened) · [All results](benchmarks/round-entry/round-roles/outcome.json)

**Kaggle practice, revision 36.** I taught the arcade pilot to change course after losing two ships near the same spot. On its first detour the next ship lasted **9.2 seconds**, compared with **15.6 seconds** going the old way. The best ten-minute balance went from **$3,150 to $3,390** on the original course and **$2,580 to $2,410** on a new seed. [Watch the two pilots](https://lucronn.github.io/sdcp/#replay-d4a173794a6a44f3) · [Check both courses](benchmarks/round-entry/stock-flight/grades/outcome.json)

**Kaggle practice, revision 35.** Changing how I said “play again” had stopped SDCP from scoring on five games. I changed how it reads the controls and it reproduced all five scoring runs from their recordings. Two independent writers then gave it 16 new ways to say the same thing. It understood **2 of 16**. [See the live games and the missed instructions](benchmarks/round-entry/round-instructions/README.md)

**Kaggle practice, revision 34.** I delayed the first hop in a road game by a quarter of a second. The old player waited out the game after crossing one row. The new player read the late receipt and crossed all eight in **9.5 seconds**. [Watch the 46-second comparison](https://lucronn.github.io/sdcp/#replay-61534605797b257b) · [Run the same delay](benchmarks/round-entry/late-road-reply/README.md) · [Check the measured result](benchmarks/round-entry/late-road-reply/live.json)

I also checked 24 choices on twelve practice games. Tapping once earned more points in 2 cases and skipping it won 5. [See the same pictures and two different choices](benchmarks/round-entry/one-less-tap/README.md)

**Kaggle practice, revision 33.** Waiting for the swing turned a zero into **38 points**. On twelve new games, rewording one instruction cut the number of games with points from ten to five. SDCP beat my last ranked player five times and tied seven times. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-ac59c46f68b3ab68) · [Test and rebuild steps](benchmarks/round-entry/restart-phrases/README.md) · [Twelve first attempts](benchmarks/round-entry/restart-phrases/transfer/summary.json)

**Reading the controls.** A small model I fine-tuned on Colab recognized 15 of 24 fresh instructions, up from two. It missed nine and accepted one bad instruction. [Colab experiment](benchmarks/round-entry/control-reader/README.md) · [Train the reader](https://colab.research.google.com/github/lucronn/sdcp/blob/main/benchmarks/round-entry/control-reader/train.ipynb)

**Kaggle practice, revisions 31 and 32.** The timer beat my AI 29–8. I changed when SDCP repeats a tap and it tied the timer. On four new games it tied the previous player four times. Fixing a missed control took PIZZAARROW from 0 to **1,474** in a rematch. [Watch the slow replay](https://lucronn.github.io/sdcp/#replay-875c7ff3db4f3ca3) · [Four first attempts](benchmarks/round-entry/paired-controls/README.md) · [Rematch and rebuild steps](benchmarks/round-entry/release-label/README.md)

**Kaggle practice, revision 30.** On twelve familiar games SDCP improved three scores and tied nine. In ANTLION, holding Space to walk took it from **2 points to 27**. A timer tapping every 0.4 seconds still beat it in three games. [Watch both runs](https://lucronn.github.io/sdcp/#replay-8e7507186d62dd07) · [Score table and rebuild steps](benchmarks/round-entry/combined/README.md) · [Check the private download](benchmarks/round-entry/combined/qualified.json)

**One key per sentence.** The player used to skip every move when I put each key in its own sentence. With the same instructions it now parks all seven crates in **7 seconds** and makes **70 verified slides in 30 seconds**. The private Kaggle download reproduced all 373 replies locally. [Compare both players](benchmarks/direction-sentences/comparison.png) · [Rebuild and test the practice notebook](benchmarks/direction-sentences/README.md#reproduce) · [Check the earlier receipt fix](benchmarks/notebook-receipts/README.md)

**Twelve seconds and two more rows.** SDCP reached 12 rows on one practice board 12.6 seconds earlier. It used the extra time to finish 14–12. Across eight new boards it cleared 100 rows to the previous release’s 92. [Watch both clocks](https://lucronn.github.io/sdcp/#replay-3d5a0b20a2cf12b1) · [Check all eight pairs](benchmarks/falling-blocks/bar-redraw/qualification.md)

**The first move after a clear.** I fixed a 32.4-second wait. SDCP cleared 12 rows instead of 9 on that board and tied on four new ones. The notebook I downloaded from Kaggle repeated all 32,791 decisions. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-2e95ff8c8aa3aed0) · [Check the saved notebook](benchmarks/falling-blocks/cleared-entry/qualification.md)

**One floor farther.** I let SDCP take the next step when every possible flower position called for the same move. It scored higher on three new maze boards and tied the fourth. The copy I downloaded from Kaggle matched all 28,296 recorded decisions. [Watch the 37-second comparison](https://lucronn.github.io/sdcp/#replay-11904f0812dff702) · [Check the saved notebook](benchmarks/maze-reserves/common-step/qualification.md)

**One sideways press instead of 26.** I waited one turn for a move the game had already accepted. The new player cleared 29 rows on three fresh boards. The previous selection cleared 21. Kaggle’s copy matched all 23,500 recorded decisions. [Watch the 32-second replay](https://lucronn.github.io/sdcp/#replay-32733473fec20768) · [Check the results](benchmarks/falling-blocks/first-shift/qualification.md)

**Same 703 keys, 5.2 seconds sooner.** I cut a short wait after 26 flower pickups. SDCP had time for two more floors. On four new practice mazes it gained 131 points on one and tied on three. [Watch the 35-second comparison](https://lucronn.github.io/sdcp/#replay-4710f9dcf6322846) · [Check the four scores](benchmarks/maze-reserves/harvest-step/fresh-boards.md)

**Three numbers, one task.** I told the player it had three disks, needed five and could never move two together. It checked every click and moved all five in 31 moves, the minimum. The notebook I got back from Kaggle matched 19,904 recorded decisions. [Watch the three games](media/practice-demos/ring-setup-instructions/three-boards.mp4) · [Check the measurements](benchmarks/ring-stacking/brief/)

**The racing driver gained one point on a new road.** The car spent an extra 0.15 seconds on the green line. Both versions crashed at the same time. Kaggle saved the new notebook privately and returned a copy that reproduced all 15,442 recorded decisions. [Watch the race](https://lucronn.github.io/sdcp/#milestone-three-frames-and-one-point) · [Kaggle and replay checks](benchmarks/racing-health/visible-bottom/README.md#the-notebook-kaggle-sent-back)

**Reading faint colors.** The earlier player stopped at levels 28 and 29. The revision read the small color differences and reached the level-30 win screen in **17.6 seconds on both boards**, on Mac and Ubuntu. [Watch both Ubuntu finishes](media/practice-demos/odd-color-tiles/two-unopened-boards.mp4) · [Check all eight final pictures](benchmarks/odd-color-tiles/faint-colors/win-check/final-screens.png)

**Reading Play on Ubuntu.** The previous color notebook spent 30 seconds at the menu on two fresh boards. Reading the label inside the button let it start in under a second and pick **23 tiles correctly on each board**. It matched all 596 decisions from the ring release across the four public games. [Watch the side-by-side replay](media/practice-demos/odd-color-tiles/reading-the-play-button.mp4) · [See all eight final screens](benchmarks/odd-color-tiles/opening-label/final-screens.png)

**Waiting for the ring to move.** On the square board the earlier player accidentally added a fifth ring and got stuck. The revision added one ring, then solved the four-ring board in **24.1 seconds and 15 drops** on both Mac and Ubuntu. It matched all 596 controls from the preceding ring player on the four public starter games. [Watch the first different key](https://lucronn.github.io/sdcp/#replay-25cb14ab79116f80) · [See the final counters](benchmarks/ring-stacking/confirmed-moves/mac-counters.png)

**It recognized a room after the animation cleared.** On a maze retry the trial collected two extra nutrients and reached 32 points 89 seconds sooner. Both players peaked at 32 on floor 4. [Compare the actual turns](https://lucronn.github.io/sdcp/#replay-3131cb56c277ba1f) · [Four-minute measurements](benchmarks/maze-reserves/uncovered-wall/)

**Two complete replays in less space.** The two four-minute Ubuntu camera pairs shrank from 436.5 to 288.2 MB. Every restored picture checked out and all 7,792 recorded decisions across four comparisons reproduced. [Watch the restored game](https://lucronn.github.io/sdcp/#replay-377d93ccbe684ea8) · [Four complete comparisons](benchmarks/maze-flower-approach/shared-arrow/ten-minutes/seek/paired/)

**What one more pickup cost.** The maze player went after a moving flower. Its 100-second score rose from 24 to 36, but it carried five fewer units of charge downstairs. In four minutes on Ubuntu the best score went from 32 to 36. The previous notebook stays selected. [Watch both players](https://lucronn.github.io/sdcp/#replay-bc4700e0adcee96b) · [Scores and release decision](benchmarks/maze-reserves/short-crossing/)

**Learning when to turn around.** On the same maze the trial reached the next floor 10.6 seconds sooner and raised its 200-second Mac score from 972 to 1,026. At four minutes on Ubuntu the score went from 1,320 to 1,302. The previous notebook stays selected. [Watch the two players](https://lucronn.github.io/sdcp/#replay-40feb237e8da7b7e) · [Four longer boards](benchmarks/maze-reserves/repeated-walk/)

**Reading one square of the maze.** Checking one original square cut full-size reads from 783 to 58. Across 999 turns the player used 13.1% less decision CPU on Mac and 15.0% less on Ubuntu. [Watch the staircase](https://lucronn.github.io/sdcp/#replay-e6189016125389b2) · [All three boards](benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/)

**Playing the version Kaggle saved.** The Kaggle download reproduced all 3,390 moves and pictures across two computers, including the one-charge battery pickup at 192 seconds. [Measurements and original pictures](benchmarks/maze-reserves/visible-charge/last-point/kaggle/) · [Watch the pickup](https://lucronn.github.io/sdcp/#replay-5bb5759e38408fb6)

**Jump to a contest picture.** Verified lookup at 3:36 took 277 → 48 ms on Mac and 613 → 57 ms on Ubuntu. [Watch the lookup](https://lucronn.github.io/sdcp/#replay-b8f00f62a5020021) · [Times, sizes and source](benchmarks/maze-flower-approach/shared-arrow/ten-minutes/seek/)

**Saving the last charge.** The one-charge rule scored 408 against 154 on the original four-minute maze and reached 1,392 on the earlier high-scoring board. The two fresh boards tied at **468** and **910**. [Watch the four games](https://lucronn.github.io/sdcp/#replay-5bb5759e38408fb6) · [Original records](benchmarks/maze-reserves/visible-charge/last-point/)

**Taking the battery one square away.** My maze player walked past a battery with one charge left. The revised rule took the battery and reached floor 12. Over the same 200-second game, the score went from 154 to 192. [Watch both pickups](https://lucronn.github.io/sdcp/#replay-9332a682a4971721) · [Original cameras and receipts](benchmarks/maze-reserves/visible-charge/) · [Watch the four-minute win and the 1,392-to-120 loss](https://lucronn.github.io/sdcp/#replay-a19d076a05bb2245)

**Remembering an empty staircase.** My maze player spent its last battery point going upstairs. On its next attempt it reached that floor with nine points left. The four-minute score rose from 42 to 72 on the original board. Two fresh boards tied at 154 and 1,392. [Watch both notebooks](https://lucronn.github.io/sdcp/#replay-9bbbb2ff64e99369) · [All clocks and pictures](benchmarks/maze-reserves/last-charge-crossing/)

**Two turns in Hextris.** Checking the rotated board let my player finish its second turn 0.2 seconds sooner on four boards. On three fresh boards it gained 456 points in one game and tied the other two. [Watch both players](https://lucronn.github.io/sdcp/#replay-101d3585cb41d0c5) · [Scores and camera timings](benchmarks/rotating-hexagon/confirmed-rotation/)

**When to give up on a flower.** My maze player spotted a wasted step, turned back and reached the next floor 0.8 seconds sooner. All three practice scores tied. [Watch the two players](https://lucronn.github.io/sdcp/#replay-30cf40c40de32ea8) · [Measurements](benchmarks/maze-flower-approach/shared-arrow/pictured-landings/missed-approach/)

**The maze player on Ubuntu.** On the first Ubuntu maze, the revised notebook reached the exact same 42-point picture **0.8 seconds sooner**. Both scored **390** on the new board. Selecting the trial required one win, so I kept the Fifteen notebook as the default. [Watch the boards](https://lucronn.github.io/sdcp/#replay-161ba1d4d3ea2006) · [Read the results](benchmarks/maze-flower-approach/shared-arrow/pictured-landings/qualification/)

**Four games on one puzzle player.** I started two games with the same numbered board and the same keyboard instructions. In the second game, every arrow moved the empty square the other way. The running notebook solved them in **10.4 and 10.8 seconds**. The previous download never moved a tile in either game. [Watch the control changes](https://lucronn.github.io/sdcp/#replay-74c430eba2bb8c93) · [Qualification](benchmarks/numbered-tiles/line-clicks/qualification/)

**116 clicks became 44 on the same puzzle.** One click can slide a whole row. The trial finds routes that use that move and checks the tiles before clicking again. It finished in 18.0 seconds, down from 46.8. [Watch the two routes](https://lucronn.github.io/sdcp/#replay-a42658f0e54f9d1f) · [Game records](benchmarks/numbered-tiles/line-clicks/)

**The puzzle player learns what an arrow moves.** Four keyboard games gave it the same instructions and two opposite settings. The previous download moved zero tiles. The trial solved all four boards. [Watch both settings](https://lucronn.github.io/sdcp/#replay-cc328d4901d3805e) · [Read the results and mouse-control miss](benchmarks/numbered-tiles/arrow-direction/)

**The preceding player could change keys between Snake games.** Each notebook stayed running for three 30-second games. Both collected **9 apples** using arrows. I switched to letter keys for game two and reassigned all four in game three. The previous download collected **zero apples in both**. The new download collected **12, then 8**. [Watch the controls change](https://lucronn.github.io/sdcp/#replay-2e8323d97f7ef35a) · [Compare the notebooks](benchmarks/growing-trail/selected-rows/qualification/)

**The menu reader now asks for three small regions.** On the same 1.5-megapixel opening it returned 10,782 full-resolution pixels. Every crop and decision matched across 25 recorded menus. In four Ubuntu game pairs the player made the next scheduled move three times, up from two. [Watch the pixels and the two downloads](https://lucronn.github.io/sdcp/#replay-0b856c552a2fb458) · [Inspect the measurements](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/label-regions/)

**The camera remembered the flash.** Four pictures of the blue pad arrived a turn late. The player clicked blue. Replaying the same turn with those four pictures removed made it wait. The corrected scorekeeper verified six rounds in all eight recent Ubuntu games. [See the four pictures and the reply](https://lucronn.github.io/sdcp/#replay-9da3d36eabc9b1f6) · [Inspect the original requests](benchmarks/four-color-memory/camera-history/)

**The start button got a new name.** In a 30-second Mac game, the current practice download stayed on the menu. The experimental text reader clicked the requested button and cleared six rounds. The newest scheduling change cut the Ubuntu button decision from 59 to 41 ms. Both builds cleared six rounds in all four Ubuntu games. Each had a decision on frame 8 twice. [Watch the two public downloads](https://lucronn.github.io/sdcp/#replay-01c4c704f1e4e5c0) · [Inspect the timing and missed updates](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/)

**The preceding notebook solved the same warehouse under three control schemes.** I kept the player running and reversed the arrows between games. Both downloads won three times. Counting the walking between pushes saved one keypress in every game, bringing the total from 78 to 75. [Watch the games together](https://lucronn.github.io/sdcp/#replay-b7a78a40c7f70d56) · [See each finish](benchmarks/crate-pushing/walking-cost/alternate-pushes/startup/qualification/)

**The preceding notebook learns which way the character moved.** With both arrow axes reversed in practice, it won in 5.8 seconds. The previous download stayed in place for 148 acknowledged Up presses. On the four ordinary organizer games the new notebook preserved all 596 Ubuntu inputs and pictures. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-ab3e1993393e969e) · [Release checks](benchmarks/crate-pushing/pictured-movement/qualification/)

**The preceding notebook can follow unfamiliar movement keys.** On the same Sokoban picture it pressed D or A to move right, depending on the game's instructions. It solved both boards in 7 seconds. The previous download waited. [Watch both layouts](https://lucronn.github.io/sdcp/#replay-bad0580f16f5060d) · [Compare the players](benchmarks/worded-game-starts/direction-bindings/sentences/)

**The preceding notebook remembers a flash it has already measured.** On the ten-minute Hard recording, the whole player used 74% less CPU on Mac and 73% less on Ubuntu. Both versions made the same 2,999 moves. [Watch the reads](https://lucronn.github.io/sdcp/#replay-fda97468322cc003) · [Compare both hosts](benchmarks/four-color-memory/four-sampled-colors/recurring-readings/qualification.json)

**The preceding notebook follows a board as its first pad starts fading.** With one repeated camera frame, the previous player waited the entire game. The revision cleared six rounds on both Mac and Ubuntu. With the ordinary camera both players cleared six. [Watch both notebooks](https://lucronn.github.io/sdcp/#replay-9db5e41b2b5bc771) · [Measurements and code](benchmarks/four-color-memory/visible-click-response/contest-selection/first-fade/)

**The preceding notebook combines color memory with swapped paddle controls.** The previous download stayed on both memory-game menus. The combined player cleared six Easy rounds and eight Hard rounds on both machines. [Watch the same 30 seconds](https://lucronn.github.io/sdcp/#replay-17d7d84732d421ed) · [Camera evidence](benchmarks/four-color-memory/visible-click-response/contest-selection/)

**The preceding notebook checks which paddle its key actually moved.** On a mislabeled court it corrected the controls in 2.4 seconds and returned eight balls in a row. The previous download missed fifteen. [Inspect the two keypresses](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/two-keypresses.png) · [Watch a midgame switch](https://lucronn.github.io/sdcp/#replay-c9fef25132849e5d)

**The preceding notebook can keep both paddles in view when one touches a wall.** On the same 299 decisions the earlier two-paddle reader could locate both paddles 35 times. Measuring two thin strips raised that to 283. On a mirrored court the previous download missed 15 balls. The new one returned nine in a row and missed once. [Watch the controls test](https://lucronn.github.io/sdcp/#replay-91e0837d88700000) · [Inspect the reader and measurements](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/qualification/)

**The preceding notebook checks court walls in a single pass.** On the same 149 keyboard Breakout decisions, player CPU fell from 178 to 114 ms on Mac and from 416 to 251 ms on Ubuntu. Both players made the same moves on fresh Breakout and Pong games. [Watch the five rows](https://lucronn.github.io/sdcp/#replay-983e3503aacf7c37) · [See the timings, controls and notebook checks](benchmarks/unfamiliar-paddle/changed-outlines/rail-scanlines/)

**The warehouse player can uncover a target.** When the character covered one of four targets, the old notebook waited. The new download took one step to look, then solved two fresh boards in **10.4 and 9.0 seconds** on Mac and Ubuntu. [Watch the first step](https://lucronn.github.io/sdcp/#replay-077ce3c4546c95cb) · [Check the fresh games](benchmarks/crate-pushing/covered-target/selection/)

Running practice locally? [Sync your workspace to the selected notebook](benchmarks/submission-output/selected-notebook/). [Get the practice runner that records missed updates](benchmarks/decision-timing/missed-reply-clocks/#run-it).

## What changed inside SDCP?

**Snake now reads 28 rows from a 600-row camera picture.** Across two ten-minute recordings, the complete player used 38.0–50.5% less decision CPU on Mac and Ubuntu and preserved all 5,998 decisions. [Watch the two readers](https://lucronn.github.io/sdcp/#replay-03cf12c1847eee96) · [Recorded measurements](benchmarks/growing-trail/selected-rows/)

**The Snake player can read a new keyboard layout while moving.** With the same four letters reassigned, the next turn needed J in one game and K in the other. On Ubuntu the experimental player collected eight pieces of food on one seed and nine on another with either layout. The download selected for that earlier comparison collected none on those layouts. [Watch the physical keys and the resulting turns](https://lucronn.github.io/sdcp/#replay-b64485eacee79f6e) · [Original cameras and code](benchmarks/growing-trail/documented-turns/)

The next Snake notebook searched all squares at the same distance together. On two ten-minute recordings the complete player used **5.7–7.7% less CPU** on Mac and Ubuntu, with all 5,998 controls matching on each host. [Watch one turn](https://lucronn.github.io/sdcp/#replay-f67a20affb7a007a) · [Measurements](benchmarks/growing-trail/route-layers/)

**The contest experiment reads buttons that used to leave it stuck.** I gave the game player SDCP’s existing desktop text reader when it couldn’t read a button on its own. It picked 10 of 12 unfamiliar targets, up from 2, and made zero wrong clicks. On Mac it got past the menu and cleared six rounds. A follow-up cut OCR worker CPU use by 75% on Ubuntu. Across four paired games it answered on frame 8 twice, up from zero. Every player received all 596 pictures and cleared six rounds. [See when frame 8 arrived](https://lucronn.github.io/sdcp/#replay-388068940791a6c6) · [Four Ubuntu comparisons](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/) [Watch the 17-second comparison](https://lucronn.github.io/sdcp/#replay-fab3742f3f73d31f) · [Measurements and experimental notebook](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/)

**The player can keep an outline when its source pixels stay the same.** At 17 seconds in Breakout, the ball and paddle moved. The old reader measured 120,000 edge positions. SDCP measured 4,096 and got the same outline. The replay shows which tiles needed work in Breakout and Pong. [Watch both courts](https://lucronn.github.io/sdcp/#replay-ae84c2f91878eda2) · [Code and measurements](benchmarks/unfamiliar-paddle/changed-outlines/)

**The practice camera can reproduce the input queue the player saw.** On the same race, clearing that queue reproduced 115 of 149 steering decisions. Keeping it reproduced all 149. A full eight-game notebook replay matched 1,192 controls in 5.8 seconds. [Watch the first different decision](https://lucronn.github.io/sdcp/#replay-9e2986b03922064c) · [Camera and measurements](benchmarks/mixed-practice-roster/complete-camera/)

**The warehouse player checks whether a wall moved before measuring the grid again.** On recorded four-crate games it used 43% less CPU on Mac and 41% less on Ubuntu through the winning push. On fresh boards three pairs matched every move. The earlier player missed one turn in the fourth. [Watch the exact pixels](https://lucronn.github.io/sdcp/#replay-558e628a60ebd59d) · [Measurements and code](benchmarks/crate-pushing/wall-scanlines/)

**Both practice cameras now take 49.5% less space together.** The recorder reuses a matching JPEG after checking its exact bytes. All eight recordings remained readable after the reference copy was removed. [Watch the two players and the disk measurement](https://lucronn.github.io/sdcp/#replay-e1d65d1f7d783a3b) · [Reproduce the measurements](benchmarks/mixed-practice-roster/)

**The player can move on when it sees a click work.** On the same two-minute Hard game it cleared 19 rounds, up from 17. Easy stayed at 14. Replaying the clicks through the ordinary desktop watcher located all 553 visible responses without returning an image. [Watch the same twelve clicks side by side](https://lucronn.github.io/sdcp/#replay-c64e92f3d1fe97ba) · [Both notebook runs and the separate desktop receipts](benchmarks/four-color-memory/visible-click-response/)

**The contest player can follow four colors through two strips of the camera.** Once it finds the board, the player asks the JPEG decoder for the rows crossing the pads. On a two-minute Hard recording, it rebuilt the full thumbnail twice instead of 492 times. All 599 moves matched. Jump to the comparison to see the rows it actually used. [Watch both readers](https://lucronn.github.io/sdcp/#replay-e503c036f2ccf016) · [Code and timed runs](benchmarks/four-color-memory/four-sampled-colors/)

**The player can tell a pad from a piece of the heading.** On Ubuntu the old reader counted five boxes and waited. The revision checked for a connected painted surface and cleared six Easy rounds and seven Hard rounds. When the camera sent an unchanged, clipped board 596 times, it measured the board once. [Inspect the five boxes](https://lucronn.github.io/sdcp/pad-reader/) · [Watch the games](media/practice-demos/painted-pad-interiors/five-boxes.mp4) · [Earlier button-reading results](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/)

**A desktop move in one round trip.** In two Linux editors the pointer had to land on whichever of two words still looked the same after the screen changed. The earlier controller sent new pictures and made eight round trips for four moves. SDCP checked the fresh pixels inside the VM and made four. Both hit the same four pixels after the same three setup crops. Median time fell from 182 to 168 ms. [Try it on the original pixels](https://lucronn.github.io/sdcp/appearance-choice/) · [Original cameras and pointer events](benchmarks/desktop-demos/appearance-choice/)

**The player remembers what disappeared.** Two Simon games flashed just one new pad each round. The previous notebook started both games and completed zero rounds. The selected notebook remembered the earlier pads and completed seven rounds on each board, on both Mac and Ubuntu. Across hosts, 57 of 64 clicks used different coordinates. All 64 hit the same pads in order. [Watch both boards](https://lucronn.github.io/sdcp/#replay-22d02fa1d54e0b6e) · [Check the cameras, controls and save results](benchmarks/four-color-memory/one-new-light/selection/)

**The contest player can answer as soon as the last light goes out.** It already knows how many flashes to expect in an established Simon round. Watching for the last pad to go dark cut the time from the last lit picture to the first answer from 450 to 50 ms. On two fresh boards that bought an eleventh completed round in one minute on both Mac and Ubuntu. [Watch the 13-second replay](https://lucronn.github.io/sdcp/#replay-057cac64ccaac884) · [Check both fresh boards on both hosts](benchmarks/four-color-memory/last-flash/)

**The contest player can count a keypress the camera has yet to show.** In Tetris, the first trial sent one extra Right and overshot. The correction waited for the tap already in flight. On board C the line count went from 1 to 3, and on D from 5 to 5. [Watch the bar at 6.20 seconds](https://lucronn.github.io/sdcp/#milestone-when-a-keypress-outruns-the-screen) · [Inspect the pictured board and try the practice notebook](benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/)

**The contest player now checks reachable road moves together.** Across three Frogger games, it made the same 1,347 decisions using **19–29% less decision CPU on Ubuntu** and **32–34% less on Mac**. On a fourth course, the live organizer got its move back in **7.02 ms instead of 8.02 ms** at the median. Both players got one frog home. [Watch the player read the lanes](https://lucronn.github.io/sdcp/#replay-e371d33a8992ec94) · [Timings, code and stock qualification](benchmarks/moving-lanes/transfer/color-reads/learned-bounds/road-margins/)

**Reading a desktop edit.** The screen already shows the letters around a blinking cursor. SDCP keeps those letters and checks which stroke moved. On 24 edits in two Linux text editors, the same OCR engine found the expected word **18 times** with SDCP and **4 times** when reading the whole selected area. Median local processing fell from **38.7 ms to 3.1 ms**. Six edits still failed. [Inspect the original pictures and both readings](https://lucronn.github.io/sdcp/editor-test/#edit-5) [Watch the same edit side by side](https://lucronn.github.io/sdcp/#replay-eecc411f61779b21) · [Original pixels, code and timings](benchmarks/desktop-demos/first-changed-text/) · [Fresh timing repeat](benchmarks/desktop-demos/first-changed-text/repeat.json)

**Showing the first desktop edit sooner.** I removed the dashboard imports from the OCR subprocess and let it start loading while the owner selects an area. On two Mac replays, a cold reader displayed the verified Linux editor change in **203 instead of 420 ms** and **190 instead of 435 ms** at the median. A warm timing limit still needs work. [Watch the measured edit](https://lucronn.github.io/sdcp/#replay-924bd49ee424febb) · [Inspect both runs and the Ubuntu comparison](benchmarks/desktop-demos/text-watch-start/)

**Checking a jump in Frogger.** The old player decoded **174,800 pixels** to check one hop. The revised player can use **1,537** around the frog and reuse the traffic it already read. It made the same **1,344 moves** with **12.8% less decision CPU on Mac** and **12.4% less on Ubuntu**. On a fresh Mac course both players reached bay 5 at 44.15 seconds. [Watch the rectangle follow the frog](https://lucronn.github.io/sdcp/#replay-f40d3c59c933a6d9) · [Code change and pixel checks](benchmarks/moving-lanes/transfer/traffic-history/hop-region/)

**Reading the next four-in-a-row picture.** When two squares changed, the revised contest player measured those two again and reused the other 40 readings. On Ubuntu this cut decision CPU through the winning drop from 719 to 375 ms on the dashed board and from 193 to 149 ms on the canvas board. Both versions won each of three fresh board setups. The first canvas run missed three camera updates after winning. [See the 18-second replay](https://lucronn.github.io/sdcp/#replay-d2c484969d219b41) · [Check the code, timings and missed updates](benchmarks/four-in-a-row/changed-disc-samples/board-region/)

**Choosing a move in four in a row.** The selected notebook reads the board and can prove that a drop forces a win. On the previously drawn game, it picked column 5 on move 17 and won at 7.3 seconds. Its opening now sets up just the reader it uses. Across four fresh rounds it answered all 596 turns. [Watch the opening](https://lucronn.github.io/sdcp/#replay-484c3430b12cb198) · [Watch the winning choice](https://lucronn.github.io/sdcp/#replay-28298e07592258a6) · [Measurements](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening-latency/)

**Rechecking a revised player.** After recording one maze, I could give a second notebook every picture, control acknowledgment and game time it would have seen. All 149 moves matched in **2.6–3.3 seconds** on Mac. An independent live run took **48.4 seconds**. On four-in-a-row the check stopped at the first differing move. [Watch both tests](media/practice-demos/recorded-requests/check-two-players.mp4) · [Reproduce the comparisons](benchmarks/submission-output/recorded-requests/)

## Contest progress

**The selected player checks whether the whole frog will fit.** At 12.2 seconds on a fresh river, both notebooks had seen the same 244 pictures. The old player jumped. The old frog missed by eight pixels. The new one waited 0.20 seconds and cleared the wall by eleven. On three fresh courses, frogs home went from **0 to 2**, **1 to 1** and **1 to 4**. [See the two landings](benchmarks/moving-lanes/transfer/departure-window/selection/landing.png) · [Watch the first different move](https://lucronn.github.io/sdcp/#replay-fc8ff1db53b8aea0) · [Compare the two players](benchmarks/moving-lanes/transfer/departure-window/selection/)

**Kaggle ran the preceding practice release.** Its first Frogger reply took 65 ms at the median across two Ubuntu workers. Its private Kaggle CPU save loaded the competition input, ran all 26 cells and compiled all six native helpers. The earlier ten-minute practice test used `pictured-column-player`. [Hosted save for that release](benchmarks/decision-timing/first-matching-reader/kaggle-save.json) · [Earlier full-length practice clocks](benchmarks/submission-output/kaggle-practice/comparison.json)

**The new contest notebook won four in a row in 3.35 seconds.** The previous player skipped every turn. The new player drew against the first computer and won against a second author’s opponent on its eighth disc. It repeated all 596 earlier moves on the four standard games on both Mac and Ubuntu. [Watch both boards](https://lucronn.github.io/sdcp/#replay-d83efdc51f9f6f9f) · [Game records and release checks](benchmarks/four-in-a-row/)

**The maze player gained 123 points in the full ten-minute game.** The notebook selected at the start of the test held **9,102** points on the January maze. The candidate held **9,225**. Each answered all 2,999 scheduled moves and drew 12,000 game frames. With 123 nutrients each, they reached floors 74 and 75. These are practice scores read from the screen. The public kit returned no score reading and saved 0 for both. I selected the combined maze notebook after it completed the four standard games and both Kaggle save layouts. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-6b5d8d70468e1775) · [Six practice boards](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/)

**Two ten-minute maze runs added 1.79 MB to an existing recording.** The standalone game pair takes 510.3 MB. Four pictures needed new image bytes. The original move logs and all 4,714 recorded picture files survive reconstruction. [How to check it](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/STORAGE.md)

**A right turn with 2.4 seconds left earned one more floor.** On a previously untested maze, both notebooks saw the same screen with 2.4 seconds left. The current player went up. The candidate went right and reached floor 17. Both had 24 nutrients, so the extra floor took the score from **384 to 408**. [Watch the turn](https://lucronn.github.io/sdcp/#replay-f169095390cd7411) · [March scorecard](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/native/first/march/scores.json)

**The racer kept its 670-point finish and recovered the points lost on two roads.** On the road where the selected driver scored 635 and crashed five times, the new driver scored **670 without crashing**. At 19.8 seconds it saw a refill eight sideways steps away and turned right. On eight previously unseen roads both drivers made the same **4,792 moves**, received the same **19,168 pictures** and scored **5,479 points** each. I kept the current contest notebook. The candidate needs to improve at least one previously unseen road to qualify. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-9294f875a844a423) · [Twelve roads and the Mac repeat](benchmarks/racing-health/straight-refill-detour/)

**The racer chose its own way through the five-crash road.** On the same two-minute Ubuntu road, the selected driver scored **635** and crashed five times. The new driver scored **670** without crashing. At 19.8 seconds a partly filled row in the health meter gave it 50 ms more to spend off the green stripe. It chose to turn right. On another road the selected car finished with 680 points and no crashes. The candidate crashed at 39.05 seconds and scored 674 across two lives. I kept the current contest notebook. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-8fd9f4d92c20c8d6) · [All nineteen roads](benchmarks/racing-health/one-extra-detour-tick/)

**A more precise health meter bought one point in eight races.** The selected driver scored 5,381 across eight new roads. Counting partial pixels in its health bar brought the total to 5,382. On the original road, Mac and Ubuntu agreed on more moves. Both still crashed five times. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-10d9c5e7a85b2256) · [Scores and recordings](benchmarks/racing-health/fractional-car-health/)

**Eleven pixels sent the racer the other way.** On the same road, Ubuntu turned left and the Mac turned right. Swapping one row of the car’s health indicator reversed both decisions in replay. Taking the right turn once on Ubuntu cut five crashes to zero and raised the two-minute total from 635 to 670. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-158a468a1ace4d7b) · [Read the results](benchmarks/racing-health/break-the-five-crash-loop/)

**The racer found the 50 ms turn on its own.** Its first life went from 313 to 346 points on the original road. Across all eight new roads, the two drivers made identical moves. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-11854bba0c999447) · [Inspect the runs](benchmarks/racing-health/one-more-outward-tick/)

**One 50 ms tap bought the racer 5.85 seconds.** On one practice road, I gave the car a second tap right as it passed an orange obstacle. Its first life went from 313 to 346 points. Over two minutes the car crashed once instead of twice. [Watch both drivers](https://lucronn.github.io/sdcp/#replay-ae058ab81850f23c) · [Check the race recordings](benchmarks/racing-health/two-crashes-on-606925/)

**Opening the image reader before the first maze move.** The wait for the first move was 22% shorter on Mac and 20% shorter on Ubuntu across three timed starts per player. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-8c67781e4250cf78) · [Every measured opening](benchmarks/decision-timing/ordinary-practice/maze-opening/)

**The maze player repeated all 2,999 moves on a second Mac.** It collected one more nutrient with a second left and reached floor 76 on its last move. It also gained a floor on two new practice boards. The current player missed turns in both January comparisons, so I kept the previous contest download. [Watch the January finish](https://lucronn.github.io/sdcp/#replay-8e6ed9a4bf2a7237) · [Game scores and release decision](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/)

**The racer made the same decisions with less CPU time.** Across 4,792 steering decisions, the new reader used 3.1% less CPU time on the Mac and 3.6% less on Ubuntu. [Watch the 27-second comparison](https://lucronn.github.io/sdcp/#replay-d841e361fb3d7164) · [Benchmarks and native races](benchmarks/racing-health/score-strip-shortcut/)

**Six blue pixels changed the racer’s next move.** The refill filter gained one point on its first road and lost 297 across all eight. [Watch the 46-second replay](https://lucronn.github.io/sdcp/#replay-98ade958d37cf1e9) · [Inspect the native races](benchmarks/racing-health/refill-only-panel/)

**Ignoring small patches of color cost the racer 408 points.** The filtered driver reached 4,878 points with 2 crashes across eight familiar roads. The earlier driver reached 5,286 with 0 crashes. [Watch the 36-second replay](https://lucronn.github.io/sdcp/#replay-27723b5eb5f07591) · [Road-by-road results](benchmarks/racing-health/stable-racing-edges/)

**Eight racing scores matched the forecast. Seven races matched every picture.** The camera driver scored 5,286 points with zero crashes across eight familiar roads. It gained 14 points over the previous experiment. [Watch the independent replay](https://lucronn.github.io/sdcp/#replay-924e18aefcf97d23) · [Turn-length comparison](https://lucronn.github.io/sdcp/#replay-ab497ca1d73b4a6a) · [Full results](benchmarks/racing-health/shorter-sideways-driver/)

**The racer recognized both escapes from the game camera.** Two practice crashes became clean finishes at 655 and 648 points. Three previously clean roads lost points. I kept the current contest notebook. [Watch the 44-second replay](https://lucronn.github.io/sdcp/#replay-2be5627c24c92bfa) · [Road-by-road results](benchmarks/racing-health/sideways-before-up/results.json) · [Notebook and original races](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-up)

**The racer cut median route-search time from 5.65 ms to 0.72 ms.** The faster notebook repeated all 1,198 steering decisions. Two separate one-turn experiments took 378 and 391 points to clean finishes at 655 and 648. [Watch the 44-second replay](https://lucronn.github.io/sdcp/#replay-3f6e33a57eb68d3f) · [Mac and Linux timings](benchmarks/racing-health/two-fresh-road-turns/)

**Holding a turn for 0.20 seconds took one life from 93 to 328 points.** The camera-only driver cut a crash on the familiar road. Both drivers tied on eight fresh roads. [Watch the 49-second replay](https://lucronn.github.io/sdcp/#replay-2b0c05bdf3a3c139) · [All scores](benchmarks/racing-health/hold-the-racing-escape/)

**Skipping one right turn took the fifth life from 61 to 314 points.** The same change on the first life cost 34 points. Five native races show where the paths split. [Watch the 39-second replay](https://lucronn.github.io/sdcp/#replay-0b020a433532e91e) · [Scores and camera measurements](benchmarks/racing-health/first-contact-on-restart/)

**The racer recognized both refills and finished with 639 points.** All 16 fresh roads tied. The previous notebook remains the contest download. [Watch the original and candidate](https://lucronn.github.io/sdcp/#replay-9ed592aded50a5dd) · [Scores and timing](benchmarks/racing-health/paired-refill-route/)

**One sideways tick took the racer from two crashes to none.** The car went from 250 to 680 points on a road it had seen. On eight new roads, one improved from 393 to 655 and seven tied. [Watch both clean finishes](https://lucronn.github.io/sdcp/#replay-ce1547581c3ae368) · [Scores and public-game checks](benchmarks/racing-health/before-the-descent/)

**The turn bought 0.20 seconds. The next life reached 468 points.** The earlier right turn cost one point on the life I changed. The car then finished the two-minute practice race with just one crash. The unchanged driver crashed twice and peaked at 250. Moving left earlier on the second life made no difference to its score or crash time. [Watch the side-by-side](https://lucronn.github.io/sdcp/#replay-ab6cc328cd74e9e1) · [Scores and original races](benchmarks/racing-health/sideways-before-crash/)

**The car steered around the wider obstacle.** I tested a driver that measures the orange obstacle against the width of its own car. Beside an **8-pixel obstacle**, it stayed on the scoring stripe and finished with **396 points and one crash**. The current driver scored **260** and crashed twice. Beside an **18-pixel obstacle**, it took the wider turn. It finished with **420 points and one crash**. The current contest driver scored **417** on that road, and the earlier health-only pilot scored **237**. [Play the side-by-side](https://lucronn.github.io/sdcp/#replay-0488aedbbefe3013) · [All sixteen roads](benchmarks/racing-health/narrow-edge-width/)

**The wider turn bought 3.35 seconds.** On one road, staying on the green scoring stripe raised the car’s best score from **260 to 396**. On another, it took a wider turn at **38% health**. By 75.8 seconds it had **92% health** and stayed on the stripe. It crashed again at 84.05 seconds, 3.35 seconds later than in the previous trial. Its best score was **237**. The current driver took the wider turn and scored **417**. [Watch both decisions](https://lucronn.github.io/sdcp/#replay-332a2b7ffd3188d5) · [Four-road results](benchmarks/racing-health/stripe-time-by-health/)

**One steering limit gained 136 points on one road and lost 180 on another.** I tested a driver that would give up at most half its next steering interval to avoid the edge of an obstacle. On one road it kept a car with 83% health on the scoring stripe and reached **396 points with one crash**, up from **260 with two**. On another it made the same choice with 38% health. That car crashed again. Its best score fell from **417 to 237**. I kept the previous contest download. [Watch the paired cameras](https://lucronn.github.io/sdcp/#replay-4c67f61a71cec76e) · [All 24 measured roads](benchmarks/racing-health/cap-stripe-time/)

**Waiting fixed one road and cost 180 points on another.** Waiting for a second matching crash score recovered a 374-point finish on a familiar road. On 16 new roads it tied 15 and lost the other. I kept the driver that changes its line after one crash. [Watch the paired races](https://lucronn.github.io/sdcp/#replay-6fd42c358261550a) · [All 23 roads](benchmarks/racing-health/confirm-the-crash/)

**Sixteen new roads, three extra points.** The selected driver waits for a crash scorecard before trying a wider line. Both drivers crashed five times on the fresh roads. On four familiar roads crashes fell from 23 to four. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-b8a2edc086886350) · [Every road and original scorecard](benchmarks/racing-health/after-result-card/fresh-roads/)

**From 21 crashes to 1 on the same road.** On the second road every picture and steering decision stayed identical. [Watch both races](https://lucronn.github.io/sdcp/#replay-cdb0c83b680661eb) · [Scores and controls](benchmarks/racing-health/after-result-card/)

**Twenty-one fewer crashes on four familiar roads.** The driver kept both difficult finishes clean. On eight new courses it gained one clean finish, lost another and finished five points behind. [Watch those two races](https://lucronn.github.io/sdcp/#replay-109cbb9869924646) · [Scores and cameras](benchmarks/racing-health/keep-height-on-costly-turns/)

**One turn changed which driver crashed.** On one road a single borrowed turn took a racer from 21 crashes to 683 points and a clean finish. On another, it reproduced the other driver's last 164 decisions on its own. [Watch the two cars](https://lucronn.github.io/sdcp/#replay-08a9a4fbbac2c1fe) · [See all six comparisons](benchmarks/racing-health/rejoined-turn-exchange/)

**The road that used to cost 21 lives.** The driver took a wider turn when it saw two consecutive brushes ahead. It finished with 691 points. Across eight new roads both drivers stayed clean and the trial lost 18 points. [Watch the camera and the two drivers](https://lucronn.github.io/sdcp/#replay-536a3518fb2d6143) · [All 12 pairs](benchmarks/racing-health/clear-the-whole-turn/)

**Two clean finishes, one expensive turn.** A new steering rule took two roads from 360 and 270 points to 665 and 676. On a third road, it turned a clean finish into 21 crashes. I kept the current contest download. [Watch the three drivers](https://lucronn.github.io/sdcp/#replay-7b0019cb2364646b) · [All 29 road pairs](benchmarks/racing-health/preserve-stripe-ticks/)

**One up press matched the next 576 pictures.** I exchanged the turn at 17.40 seconds. The wider driver followed the released run for another 28.8 seconds, then still crashed. The reverse exchange gave the release nine extra points. [Watch the two roads](https://lucronn.github.io/sdcp/#replay-c1c83163d3e92fe1)

**One steering press, 50 ms apart.** I swapped the opening press. The released driver scored 661 both ways. The trial scored 360 and crashed at the same instant both ways. Their next steering difference came at 17.40 seconds. [Watch the four runs](https://lucronn.github.io/sdcp/#replay-dc509d682a3769bf)

**A wider turn in Off Line.** One road went from 21 crashes to a clean finish. The trial lost 395 points across eight new roads, so I kept the existing contest download. [Watch the winning and losing roads](https://lucronn.github.io/sdcp/#replay-feaeadf645d12a6b) · [All 21 pairs](benchmarks/racing-health/keep-turn-direction/)

**Reading the same Hextris board with less CPU.** The two notebooks made 299 identical decisions on a fresh board. Median CPU per decision went from 2.37 to 1.99 ms. [Watch the April game](https://lucronn.github.io/sdcp/#replay-e5e1d73e4208bbf6)

**Two minutes at the Hextris board.** The new contest notebook scored 2,466 against 553 on one new board and 1,414 against 25 on another. It matched all 596 moves from the previous release in four public-game openings. [Watch the side-by-side](https://lucronn.github.io/sdcp/#replay-7c427d666809580a)

**Learning to turn the Hextris board.** The released notebook spent both attempts staring at the play button. I gave the trial a way to start, then turn toward matching colors. On two new boards the scores rose from 9 to 27 and 27 to 34. [Watch the two players](https://lucronn.github.io/sdcp/#replay-7e2ee5e83a98148c) · [Scorecards and original pictures](benchmarks/rotating-hexagon/)

**Twenty paired races with the same steering keys.** On eight new roads, changing only their timing cost 304 points and two extra crashes. [Watch the two cars](https://lucronn.github.io/sdcp/#milestone-the-same-turn-50-milliseconds-later)

[Explore the six original Linux desktop milestones](benchmarks/desktop-demos/core-gates/) · [Watch the original Linux desktop trials](https://lucronn.github.io/sdcp/#milestone-the-original-linux-desktop-trial-recordings) · [Browse working footage](https://lucronn.github.io/sdcp/#working-footage) · [Watch GPT and SDCP on the same track](https://lucronn.github.io/sdcp/#milestone-what-happens-when-the-road-waits-for-gpt)

I’m building a faster way for an AI agent to use a desktop. A model can spend longer looking at a screenshot than the screen spends looking like that. SDCP reads visible changes locally and gives the model measurements it can use to choose its next move.

On Linux, SDCP gets window geometry and changed regions from the compositor and requests pixels when it needs to read an area. In a game that supplies only screenshots, a local reader measures what’s visible in the frame. In the racing comparison, GPT chooses the controls. In the maze and mining demos, the competition notebook chooses them with rules you can check against the replay.

**The February detour.** At 14.2 seconds in February the previous player entered a side branch. The trial turned back to check a longer corridor it had just seen. The previous player finished in **4:03.050** and the trial in **3:23.300**, 39.75 seconds sooner. On the unopened January course, both finished in **4:12.150**. Both players finished all seven practice mazes. [Watch both cameras](https://lucronn.github.io/sdcp/#replay-9cb26f28d18f9d06) · [All seven games](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/seen-junction/games.json)

**Six practice mazes, six finishes.** The old notebook timed out in May. The new one took a 0.15-second step left, saw a way through and finished in **4:18.900**. It was **1.80 seconds faster** on an unopened September maze, **39.75 seconds slower** in February and tied on three others. [Watch May side by side](https://lucronn.github.io/sdcp/#replay-6342ca275288c8bb) · [All six results](https://github.com/lucronn/sdcp/releases/tag/five-first-person-maze-finishes)

**Earlier doorway trial.** My released notebook finished December in **4:23**, February in **3:23** and April in **1:52** on Ubuntu. The doorway trial also finished June in **4:00**. Watch it step around two walls in May. Its map grew from 11 positions to 17 across the two attempts. It still spent ten minutes looking for the exit. [Watch May in eight seconds](https://lucronn.github.io/sdcp/#replay-d83497f467182cf4) · [Compare all five games](https://github.com/lucronn/sdcp/issues/144#issuecomment-7972706144)

**A faster first look.** Finding the game and choosing the opening move used **35–51 ms of CPU** on Ubuntu, down from **59–81 ms**. I played all three mazes again. Every one of the 8,997 decisions matched, right down to the finish times. The first reply reached the game sooner twice. February took 22 ms longer. [Three games on the clock](https://github.com/lucronn/sdcp/issues/144#issuecomment-7972423464) · [CPU measurements](https://github.com/lucronn/sdcp/issues/144#issuecomment-7972358027) · [Released notebook](https://github.com/lucronn/sdcp/releases/tag/faster-first-maze-picture)

**Finding the exit from the game camera.** My previous notebook spent ten minutes in each maze and timed out twice on my Mac. I let it take one more look to measure the corridor width. It finished December and February in **3:19 and 1:35 on Mac**, then **4:12 and 3:24 on Ubuntu**. On an unopened November course it finished on its first try, just **0.2 seconds** ahead of the other notebook. [Watch both original mazes in 21 seconds](https://lucronn.github.io/sdcp/#milestone-one-notebook-finishes-both-original-mazes) · [Ubuntu recordings](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970953356) · [November comparison](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970954646)

**Half a doorway was enough.** My April notebook walked for ten minutes and timed out. The next version stepped sideways when a wall blocked half the view. It found the exit in **1:52**. [Watch the 20-second replay and the finish screen](https://lucronn.github.io/sdcp/#milestone-from-the-blocked-april-doorway-to-the-finish-screen)

**Reading a quarter of the picture.** Once my player finds the maze, it checks the lower part of the frame. On Ubuntu it used 44% less CPU to make the same decisions in December and 49% less in February. Both finish times stayed the same. [Watch the nine-second replay](https://lucronn.github.io/sdcp/#milestone-the-part-of-a-maze-picture-the-notebook-actually-reads) · [Download the tested notebook](https://github.com/lucronn/sdcp/releases/tag/exact-maze-floor-crop)

**Four games in stock order.** The organizer received **2,354 of 2,384 scheduled replies**. 1,860 controls matched the previous complete run. I kept the previous release. [Watch the comparison](https://lucronn.github.io/sdcp/#milestone-four-games-in-stock-order)

**Flying from the manual.** The release stayed on the menu when I gave it the author’s control table. The trial cleared eight gates on each of two courses. [Watch the replay](https://lucronn.github.io/sdcp/#milestone-flying-from-the-manual)

**Steering before the next gate.** The pilot went from five gates to eight in October and from zero to eight on a course it had never flown. Both trials lasted the full 45 seconds. [Watch the 20-second comparison](https://lucronn.github.io/sdcp/#milestone-steering-before-the-next-gate)

**When the pilot tracked a pillar.** The trial found the plane on all 869 scorable pictures. In two fresh games the pilots still tied on gates. [See the two tracking boxes](https://lucronn.github.io/sdcp/#milestone-when-the-pilot-tracked-a-pillar)

**Three courses on the game clock.** Across three courses the full reply went from 21.07 to 19.23 ms at the 95th percentile. I released the faster reader. [Watch the clocks](https://lucronn.github.io/sdcp/#milestone-three-courses-on-the-game-clock)

**Timing the retry prompt.** Retry checks took 37% less time at the 95th percentile in the first timing and 10% less on a repeat. Both pilots made the same 224 moves in a fresh game. [Watch the comparison](https://lucronn.github.io/sdcp/#milestone-timing-the-retry-prompt)

**Another gate after Game Over.** The previous pilot stayed on the loss screen. The retry pilot restarted and cleared another gate before time ran out. I released the delayed retry. [Watch them side by side](https://lucronn.github.io/sdcp/#milestone-another-gate-after-game-over)

**A second flight.** The first retry reached the game a quarter-second after a crash. Nothing happened. At 2.25 seconds, both pilots restarted and cleared another gate. [Watch the new gate](https://lucronn.github.io/sdcp/#replay-c8ba7ba8af96dd6d?t=13.5) · [Both flights](https://lucronn.github.io/sdcp/#milestone-a-second-flight)

**The key went through.** The plane read “Press Space to retry” and pressed Space. The organizer accepted the key. The next 268 pictures still said Game Over. [Watch the earlier side-by-side](https://lucronn.github.io/sdcp/#milestone-the-key-went-through)

**Ten pixels below the rim.** I tried saving room for the sixth gate. The trial hit the first one in 10.95 seconds. The released pilot cleared five. [Watch the two flights](https://lucronn.github.io/sdcp/#milestone-ten-pixels-below-the-rim)

**One game at a time in the mine.** In ten minutes on August’s map the trial dug **94 blocks** and bought **10 buildings**. The released player dug 72 and bought 3. On July’s map the trial dug 19 blocks to the release’s 16. Each bought 3 buildings. I released the scouting change. [Watch the games](https://lucronn.github.io/sdcp/#milestone-one-game-at-a-time-in-the-mine)

**Four ten-minute games in the mine.** On the August map the trial dug **94 blocks** and bought **10 buildings**. The released player dug 71 and bought three. On the November map both dug 104 and bought 15. On the August map, the released player answered 2,997 of 2,999 scheduled turns. I kept the released notebook. The test required a complete record from each game. [Watch the games and inspect the missing pictures](https://lucronn.github.io/sdcp/#milestone-four-ten-minute-games-in-the-mine)

**The same maze in two Linux displays.** On x86-64, the same 30-second maze took **72 seconds headless and 51 seconds in a virtual display**. Running them in reverse order gave the same 29% saving. On ARM64 both modes took about 58 seconds. [Watch the clocks](https://lucronn.github.io/sdcp/#milestone-the-same-maze-in-two-linux-displays)

**The sixth gate.** Letting go sooner put the plane 28 pixels closer to the opening. It still crashed at 31.2 seconds. [Watch the last frame from both flights](https://lucronn.github.io/sdcp/#replay-a9de656524ece61d?t=15)

**Flying through the gaps.** The previous notebook crashed at the first gate on all three courses. The new player cleared **8, 5 and 8 gates**. [Watch the comparison](https://lucronn.github.io/sdcp/#milestone-flying-through-the-gaps)

**Ten minutes in the mine.** On the same map, the previous notebook lost its base in 1:34. The revision mined 72 blocks and was still playing after 9:59, when the run ended. [Watch the side-by-side replay](https://lucronn.github.io/sdcp/#milestone-ten-minutes-in-the-mine)

**Buying generators from rewritten instructions.** The previous notebook got into the mine and bought nothing. The revision dug out 12 blocks and paid for two generators on Mac and Linux. [Watch the six-stone purchase](https://lucronn.github.io/sdcp/#milestone-two-generators-from-rewritten-instructions)

**Giving the maze player the answers.** Replaying the same moves cut decision CPU by 98%. On ARM64, 30 seconds of maze still took 50.4 seconds. On x86-64 the biggest saving was 0.4 seconds. [Watch the two players](https://lucronn.github.io/sdcp/#milestone-playing-the-maze-without-choosing-the-moves)

**The last $40.** Two pictures showed the pilot had earned $910. The practice scorer stopped at $870. The updated runner counted the pickup on the same replay. [Watch the closing pictures](https://lucronn.github.io/sdcp/#milestone-the-40-between-decisions) · [Get the practice runner](https://github.com/lucronn/sdcp/releases/tag/flight-closing-receipts)

**Flying past the shield.** Skipping one risky pickup bought 1.6 seconds on the original flight. Across two fresh Mac flights the scorer confirmed $1,830 for the release and $1,890 for the trial. They finished with 12 and 9 ships, respectively. I kept the released notebook. [Watch the three comparisons](https://lucronn.github.io/sdcp/#milestone-flying-past-the-shield)

**Flying from rewritten instructions.** The previous notebook earned $40 in each Mac flight. The revision earned $540 and $590. On Linux it earned $560 while the previous player stayed on the menu. [Watch the two players](https://lucronn.github.io/sdcp/#milestone-flying-after-the-instructions-change)

**Reading the Linux flag.** A one-pixel difference in flag artwork stopped the player at 11 safe squares. Reading the button alongside the board got all 80 and a win in 51.7 seconds. It also won one of four new boards. [Watch the Linux comparisons](https://lucronn.github.io/sdcp/#milestone-reading-the-linux-flag)

**The last flag.** Opening every safe square got silence. On the same practice board, marking the remaining 17 mines brought up “YOU WIN!” at 46.7 seconds. [Watch the two runs side by side](https://lucronn.github.io/sdcp/#milestone-the-last-flag)

**Two flags and a safe square.** On an unseen Minesweeper board the previous player opened seven squares. Using the pictured help button let the trial clear all 80 safe squares in 26.5 seconds. [Watch the board and check the moves](https://lucronn.github.io/sdcp/#milestone-two-flags-and-a-safe-square)

**Eight charge and a battery nine moves away.** On two boards my maze player had eight charge. In one room a battery was six moves away. In the other it was nine. Using that difference on retries took December from 1,216 to **1,260** and kept September at 957. [Watch the two rooms](https://lucronn.github.io/sdcp/#milestone-eight-charge-and-a-battery-nine-moves-away)

**The second right arrow.** My maze player waited when its memory and its corridor planner agreed. Fixing that got it to 1,216 points **14 seconds sooner** on one board and 957 points **19.2 seconds sooner** on another. [Watch the comparison](https://lucronn.github.io/sdcp/#milestone-the-second-right-arrow)

**Past floor seven with two charge left.** My maze player remembered a route through an earlier room and carried six extra units of charge upstairs. Its ten-minute best went from floor seven and 84 points to **floor 29 and 957**. [Watch the two routes](https://lucronn.github.io/sdcp/#milestone-past-floor-seven-with-two-charge-left)

**A flower on the last move.** Remembering where three flowers had moved helped my maze player catch one on its last charge. Its ten-minute best rose from 84 to 98. Floor seven still won all eight attempts. [Watch both players take the same turn](https://lucronn.github.io/sdcp/#milestone-a-flower-on-the-last-move)

**Eight attempts ended on floor seven.** My maze player answered every turn in ten minutes and ran out of charge on the same floor eight times. The new practice scorecard puts its best 84 points beside the 902-point reference. [Watch the replay and see the scorecard](https://lucronn.github.io/sdcp/#milestone-eight-attempts-ended-on-floor-seven)

**Giving the Breakout paddle its missing move.** On the widest Breakout board, matching a key press to the next picture raised verified returns from 2 to 14 in 30 seconds. [Watch the three players](https://lucronn.github.io/sdcp/#milestone-giving-the-breakout-paddle-its-missing-move)

**Finding the paddle inside the court.** On four Breakout boards my installed player got 3–5 bricks off the wall at once. The revision got 12–16 and kept all three spare paddles on two boards. [Watch the four comparisons](https://lucronn.github.io/sdcp/#milestone-finding-the-paddle-inside-the-court)

**Eleven rows on two Tetris boards.** My previous notebook cleared four. The new one saw the next piece and waited for its last sideways move to appear on screen. It cleared eleven. Both notebooks cleared eight on the older three-minute board. [Watch the two fresh boards and the older-board check](https://lucronn.github.io/sdcp/#milestone-waiting-for-the-last-tetris-shift)

**Can it return the ball?** The Breakout player sent two balls back and missed three. The full-speed replay shows where each one landed. [Watch the five encounters](https://lucronn.github.io/sdcp/#milestone-two-returns-and-three-misses-in-breakout)

**Steering a falling piece.** In four 30-second Tetris games my start-only player landed eight pieces. The revision landed 22, cleared two rows and answered all 596 decisions. [Watch the four games](https://lucronn.github.io/sdcp/#milestone-steering-a-falling-piece)

**Starting Tetris and Breakout.** The old player spent 30 seconds on each title screen. With the same instructions, the revision landed a piece and broke a brick. It also missed one scheduled decision, so I kept the old notebook installed. [Watch the comparison](https://lucronn.github.io/sdcp/#milestone-starting-tetris-and-breakout)

**A race by any other name.** With the game name hidden from the contest packet and the instructions rewritten, my original player scored 5 and the revision scored 169. In a wider window with a second wording, the old player stayed on the menu and the new one scored 171. [Watch the side-by-side](https://lucronn.github.io/sdcp/#milestone-driving-the-race-after-the-instructions-change)

**Same pushes, 24 fewer walking steps.** On ten more warehouse layouts, my player found shorter walks on seven and tied on three. I played the board with the largest predicted saving. Both players parked four crates with 16 pushes. The new one finished in 6.8 seconds, down from 11.6. [Watch both players and check their paths](https://lucronn.github.io/sdcp/#milestone-fewer-trips-between-warehouse-crates)

**Turning a corner.** My racer can send its next two arrows in one reply. The car reached the same spot in 400 milliseconds that took 500 with two replies. Pressing both together sent it straight. [Watch the comparison and check the game pictures](https://lucronn.github.io/sdcp/#milestone-turning-a-corner-in-400-milliseconds)

**A fresh warehouse in 11.2 seconds.** My installed player reached one of four goals in a minute. The crate planner read the new board and parked all four in 18 pushes. On the original seven-crate puzzle it won in 7.8 seconds. [Watch the fresh board](https://lucronn.github.io/sdcp/#milestone-a-new-warehouse-in-11-2-seconds) · [Watch the original comparison](https://lucronn.github.io/sdcp/#milestone-pushing-seven-crates-into-place) · [Check the scores](benchmarks/crate-pushing/goal-check/)

**Did the dig actually finish?** My recorder could verify 11 of 46 dig requests. Checking the game picture that arrived 50 milliseconds before the next decision raised that to 39. [Watch the 14-second example](https://lucronn.github.io/sdcp/#milestone-the-dig-between-two-decisions) · [Check the original game pictures](benchmarks/cavebots/neighboring-rocks/)

**My miner tried to dig its own robot.** A second picture stopped the click. It made two fewer requests and finished the same 19 digs, so I kept the installed player. [Watch the two players](https://lucronn.github.io/sdcp/#milestone-the-rock-that-walked-away) · [Browse the archived desktop scrolling trials](https://lucronn.github.io/sdcp/#milestone-following-two-shapes-that-move-apart)

**What if the screen hasn’t changed?** On three card games my agent made the same 897 decisions while using 30% to 40% less CPU. The new notebook is selected on my Mac. [Watch it play a fresh shuffle](https://lucronn.github.io/sdcp/#milestone-reading-the-same-card-picture-once) · [See the measurements](benchmarks/card-pairs/picture-reuse/)

**Can it remember a card it can no longer see?** It matched all six fruit pairs in 23.45 seconds. On a fresh emoji shuffle, the repair matched all eight pairs in 29.65 seconds. It later cleared all five pairs on a smaller window in 38.2 seconds. [Watch the selection game](https://lucronn.github.io/sdcp/#milestone-five-pairs-in-a-smaller-window) · [Watch the emoji comparison](https://lucronn.github.io/sdcp/#milestone-learning-when-two-cats-are-different) · [Watch the hand and the falling buses](https://lucronn.github.io/sdcp/#milestone-getting-the-hand-out-of-the-way) · [Watch the original fruit game](https://lucronn.github.io/sdcp/#milestone-remembering-a-pineapple-after-the-card-turns-over)

**2048 on the contest clock.** Two notebooks took the same 1,114 moves to win the original animated game on my Mac. The one that could act while the tiles were moving finished **6.8 seconds sooner**. [Watch both games](https://lucronn.github.io/sdcp/#milestone-winning-2048-with-the-same-arrows-6-8-seconds-sooner) · [Watch the two winning moves](https://lucronn.github.io/sdcp/#milestone-the-two-moves-that-made-2-048) · [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/animated-2048-full-board/sdcp-contest.ipynb)

**Falling-block demo.** My player waited 21.6 seconds after a square landed and the next piece appeared. Two pictures were enough to tell which piece was moving. The updated reader requested a rotation in 0.2 seconds and the bar visibly turned. [Watch the 14-second side-by-side](https://github.com/lucronn/sdcp/raw/refs/heads/main/benchmarks/falling-blocks/placement/double-descent/reacquire/recovery.mp4) · [Game results](benchmarks/falling-blocks/placement/double-descent/reacquire/)

**Follow the project.** I track experiments in GitHub issues and publish the scores, original pictures and decisions about what shipped. [Milestone tracker](https://github.com/lucronn/sdcp/milestone/1) · [Progress log](PROGRESS.md)

**New contest notebook selected on Mac and VPS.** The challenger won one independent maze board by 738 points and tied two, including the reserved final board. All 17,994 scheduled turns arrived. In eight fresh practice games the release used 35–44% less decision CPU through its first arrow. [Scores, original recordings and installation checks](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/food-value/) · [Opening timings and board-filter test](benchmarks/maze-startup-strip/selected-release/)

**Two live maze scores recovered.** The new player kept the 851-point April gain and recovered the 1,449 points the previous trial lost in June. It matched every picture and move of the stronger earlier player on each board. [See the scores, original screens and independent test dates](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/food-value/)

**Six known maze boards qualified.** On the last three, the new player matched all 8,997 screens and moves from the earlier high-scoring games. Three small patches restored missing readings in the old recordings. The largest was 2,311 bytes. [Score screens and replay results](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/remaining-known/)

**Four games on two hosts.** The maze repair held the installed player's results in racing, maze navigation, mining and space flight. It delivered all **2,384 scheduled moves**. [Four original game screens, timings and code](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/four-games/)

**An unfamiliar puzzle.** The old player finished a fresh board in 33 clicks. The new one read the tiny diagrams on the tiles and finished the same board in 13. [Watch the 17-second comparison](benchmarks/pictured-toggle-puzzle/tile-diagrams/replay.mp4) · [One prediction against the actual game](benchmarks/pictured-toggle-puzzle/tile-diagrams/first-click.png)

**July maze.** One different move took the player to a battery and two more flowers. It reached floor 54 and scored **4,266**, up from floor 52 and 4,056. All 2,999 decisions arrived in the ten-minute practice. [Watch the 13-second comparison](benchmarks/maze-intercept-exit/played.mp4) · [Original game pictures and measurements](benchmarks/maze-intercept-exit#the-ten-minute-july-result)

That July notebook also scored **3,692 in November** and **9,828 in June**. The latest maze player recovered **52 points on April 17** and kept the earlier highs of **10,320 on April 24** and **1,632 on September 16**. It answered all **8,997 moves**. I replayed every decision offline from the opening pictures and board readings. The three games supplied 4.16 GB of pictures during live play. The replay used 74.95 MB of picture input. [Three original game screens, the detour and the scorecards](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/) · [Earlier practice scorecards](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/)

**Cavebots counter.** The game showed 13 iron. My agent read 19. The fix brought it from 48 to 101 correct readings on 104 tricky counter fields. It’s running on my Mac and the VPS. [The picture and both machines’ results](benchmarks/cave-three-nine/selection)

**Latest racing trial.** The racer can read a healing pickup with just two blue columns visible. It recovered four lost points on a saved course. The new organizer scores were **699 and 694**, against **699 and 695** for the parent. [Four pictures and the race results](benchmarks/racing-pickup-edges)

**Cavebots release.** Cavebots reused a resource reading whenever the entire counter strip matched. The new notebook made all 768 replayed moves the same way and used 11.7% less decision CPU on Linux. [Pictures and timings](benchmarks/cave-counter-reuse)

**Racing milestone.** A full-health car can take a shorter route through a cluster of obstacles. The new contest notebook scored 3,537 to the original’s 3,490 over ten minutes. Both reached the time limit. [Watch the first obstacle](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/racing-health.mp4) · [Original pictures and results](benchmarks/racing-health)

**Driving demo.** GPT took 67 seconds to answer during a one-minute race. A small local screen reader let the car restart while it waited. Across both courses the mean wait to get driving again went from 3.36 s to 0.37 s, capped at four seconds per finish. [Watch the three drivers side by side (2:06)](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/restarting-a-race.mp4) · [Six-race scorecard](PROGRESS.md#restarting-while-gpt-is-busy)

**A 22-second demo.** Two agents click the same unreachable rock. One reads the game's warning and starts its next dig in **1.2 seconds**. The other takes **7.2 seconds**. [Watch the side-by-side](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/cavebots-next-dig.mp4) · [What counted as a dig](PROGRESS.md#when-the-rock-was-out-of-reach)

## Same driver, same twelve pictures

I gave GPT-6.2 Sol twelve racing-game frames twice. On one pass it saw each screenshot. On the other it got the car position, lane markings and colored objects measured from those exact pixels. I kept the model, instructions, controls, service tier and reasoning setting the same.

| What I measured | Screenshot | SDCP |
| --- | ---: | ---: |
| Median time to return a valid move | 1.83 s | 1.08 s |
| Observation bytes across 12 turns | 82,926 | 3,898 |
| Valid replies | 12/12 | 12/12 |
| Valid moves ready within 1.5 seconds | 2/12 | 9/12 |

I counted the 1.5-second result after the original race and fixed that deadline before the next courses. SDCP returned a move sooner on 11 of 12 pictures. In four live races, each approach won once. Reading the road faster is apparently easier than driving on it. [Download the 26-second comparison](https://github.com/lucronn/sdcp/releases/download/race-comparison/same-model-race.mp4) · [Inspect the finish screens](media/score-cards.png)

[![Side-by-side replay of the screenshot and SDCP drivers](media/race-preview.jpg)](https://github.com/lucronn/sdcp/releases/download/race-comparison/same-model-race.mp4)

The latency includes building the observation, waiting for the model and checking its reply. The byte counts cover the observation content alone. These are local practice results from Kaggle’s Generalist Gaming Agent competition. [Individual timings](benchmarks/matched-turns.csv) · [Competition](https://www.kaggle.com/competitions/generalist-gaming-agent)

## Reading a Linux desktop

In the dispatch demo, the agent reads four orders in Chromium, saves its ledger in Mousepad and checks it against a carrier manifest. One order needed 15 units. The truck had 3. [Watch the manifest audit and inspect the saved report](https://lucronn.github.io/sdcp/#milestone-reading-a-carrier-manifest-with-its-columns-rearranged)

I also timed the dashboard reading a selected label in a real Linux window. From opening the connection to returning verified text, the first read went from **945 ms to 471 ms** at the median over eight trials per version. The old reader found words in all eight empty boxes. The revised reader correctly left all eight blank. [All 48 desktop reads](benchmarks/desktop-reads.csv)

## Check the numbers

Download or clone this repository and run `python3 benchmarks/check_race.py`. It uses the Python standard library and pairs the two observations by their original frame and image hash. GitHub reruns both the timing check and the pixel reader with each update. [Benchmark runs](https://github.com/lucronn/sdcp/actions/workflows/benchmark.yml)

To see what the model received, run the pixel reader on an original screenshot. Its only dependency is Pillow. The last command checks all twelve results, byte for byte, against the measurements recorded during the race benchmark. [Example screenshot](benchmarks/frames/248.jpg) · [Reader source](benchmarks/road_pixels.py)

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow
.venv/bin/python benchmarks/road_pixels.py benchmarks/frames/248.jpg
.venv/bin/python benchmarks/road_pixels.py --verify
```

I publish measured changes here, including trials I decide to keep out of the competition notebook. [Progress log](PROGRESS.md) · [Open work](https://github.com/lucronn/sdcp/issues)
