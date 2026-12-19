# The flower that cost floor 49

The July trial reached **floor 52 and 4,056 points**, up from floor 49 and 3,577. Both ten-minute runs received all 2,999 scheduled decisions with zero action errors, refusals, drops or replacements. Their first 1,767 pictures and replies matched. On the next picture one player went left and the other went down. [Watch the recorded comparison](replay.gif) · [Verify the July result](july-live.json) · [Peak game picture](july/pictures/eb188a12752ed7b7a309c6a8b0d5c80e61784892e4527e92b76165ae77cac42f.jpg)

![The two players start at the same junction. The selected player depletes on floor 49 while the trial reaches floor 50.](replay.gif)

The selected player ran out after seven moves. The trial reached a battery on move five. On move eleven it picked up the flower the original player had tried to catch. I followed it through 24 original pictures, from the junction until it disappeared and the food counter rose from 73 to 74. After a second battery, the trial reached floor 50 in 23 moves with seven charge left. The trial followed the first five arrows of the 17-move stationary route calculated before play, then turned back toward the flower. [Follow the flower in the original pictures](flower-history.json) · [Trace both batteries and the stairs](july-live.json)

The ring marks the player in each original game image. The replay holds the selected player's final picture after depletion. Both routes are aligned by game time from the identical junction. The two battery pictures differ from the recorder’s normalized terrain at one unrelated tile. The pictured player positions and charge counters agree. Run `python live.py july candidate`, `python flower.py july` and `python figure.py` with Pillow and Polars to recheck the result and rebuild the replay.

The same run ended on floor 52, two charge short of the nearest battery when it entered. An earlier approach to a floor-50 flower could have kept those two charge on the recorded flower positions. [See the two seven-step approaches](floor-52)

## Why this junction


At its July high score, the selected player had **seven charge** and a choice. Down could still take it through two batteries to the stairs. Left took it toward a flower. It went left and ran out seven moves later, at **3,577 points**. I replayed all 2,999 inputs to check which part of the notebook chose left. It was the flower rescue. [Original score picture](../maze-flower-response/july-control/pictures/651e6aaf1ba08d3bb23f8666d7208a69a0b389ab071bfbdbde72a1cc30f3da88.jpg) · [Decisions before depletion](selected-trace.json)

I checked every low-charge decision in three selected games where an arrow toward empty ground or a wall gave up the last stationary exit and there was no flower immediately next to the player. Eight qualified. **Five collected food and three ended in depletion.** All five productive gambles gave up a route offering just one charge on exit. On floor 49 the available route offered two. It was 17 steps long. An outside tile changed between the entry picture and the junction. All 17 steps had the same terrain in both readings. The route is a calculation. The selected player’s trip and depletion are recorded. [Routes and actual outcomes](results.json) · [Floor-49 test](https://github.com/lucronn/sdcp/issues/35)

Run `python check.py` with Pillow and Polars installed to recalculate the route costs, check the opening photo and follow the outcomes. With the selected participant’s native runtime and organizer dependencies, run `python decision_trace.py /path/to/runtime /path/to/organizer /path/to/benchmarks` to reproduce the recorded policy decisions.

## The frozen player

I changed the rescue decision for an empty step or a wall bump. If a known route can leave at least two charge at the stairs and the chase would leave no positive route, the player takes the first step of the known route. It still takes adjacent pickups and can still gamble an exit worth one charge. Five of the eight original gambles collected food. The new rule kept all five. [Rebuildable patch](rescue.patch) · [Original junction picture](floor-49-junction.jpg) · [Frozen identities and criteria](https://github.com/lucronn/sdcp/issues/35#issuecomment-7861198332)

Mac and Linux built the same notebook and first changed the July key at **353.6 game seconds**, after **1,767 identical replies**. When I asked the new rule what it would do but let the old player keep driving, all 2,999 July controls matched. It proposed exactly one change. All 2,999 April controls matched without intervention. Six focused tests passed on each host, alongside 76 existing Mac and 53 existing Linux checks. [Mac replay](mac-replay.json) · [Linux replay](linux-replay.json) · [Focused cases](test_policy.py)

The original selected September recording can be replayed continuously for 1,034 decisions before an optical input is missing. Another ten-minute September game retained the optical inputs for every decision it received. Both players reproduced **all 2,997 issued controls** on that recording, on both native hosts. It missed two scheduled decisions. [Selected notebook](september-selected.json) · [Trial notebook](september-candidate.json)

Rebuild the candidate with `python ../racing-reserve/build.py selected.ipynb trial.ipynb --evidence . --patch rescue.patch`. On each native host extract and compile the notebook helpers, then run `python test_policy.py /path/to/trial-runtime /path/to/organizer` and `python replay_policy.py /path/to/trial-runtime /path/to/organizer /path/to/benchmarks`. Run `python september.py /path/to/runtime /path/to/organizer /path/to/benchmarks selected` or use `candidate` for the trial runtime.

## Four-game delivery

The frozen notebook finished four 30-second Linux games with zero action errors. It received 594 of 596 scheduled decisions, missing one in racing and one in the maze. It measured 169 racing points, 20 maze points, at least 29.0 seconds of continuous Cavebots HUD and 550 in-game dollars. The first run used three renderer threads. [Linux receipts](linux-circuit.json) · [Repeat criteria](https://github.com/lucronn/sdcp/issues/35#issuecomment-7861310655)

The Mac delivered all **596 of 596** decisions with zero errors. The four games showed 169 racing points, 20 maze points, at least 29.0 seconds of uninterrupted Cavebots HUD and 540 in-game dollars. The full April result is below. The ten-minute September game is in progress. [Mac receipts](mac-circuit.json)

The registered one-thread Linux repeat delivered **582 of 596** decisions. Racing missed three, the maze one and Cavebots ten. The four games showed 169 racing points, 20 maze points, at least 18.8 seconds of continuous Cavebots HUD and 550 in-game dollars. In racing the frame-244 reply took 7.159 ms. Its game receipt says frame 256 had already rendered. In Cavebots the frame-20 reply took 1,651 ms and the next decision arrived at frame 56. I registered a fresh run with thread-level scheduling clocks to investigate the two kinds of delay. [One-thread receipts](linux-one-thread.json) · [Clock experiment](https://github.com/lucronn/sdcp/issues/22#issuecomment-7861478601)

## The April score check

The selected notebook scored **352** on floor 16 with 22 food. The trial scored **336** on floor 16 with 21 food. It missed five of 2,999 scheduled decisions, with zero action errors. The first 1,858 pictures and actions matched. The first difference was frame 7,436, which the trial never received. The notebook had previously reproduced all 2,999 selected April controls on both native hosts. I queued a single isolated repeat once the existing Mac practice batches finish. [Full April comparison](april-result.json) · [Trial peak picture](april/pictures/6531d6e24357d3fa89659378b5c3c89eb02c2ba11841a2c9f2c4454aa0d53229.jpg)

## The September score check

The trial scored **1,504** on floor 32 with 47 food and received all 2,999 decisions. The selected player recorded the same score, floor and food and missed one decision at frame 4,140. Their first 1,034 pictures and actions matched. September passes the score and delivery check. April and the Linux circuit still need a clean run. [Full September comparison](september-result.json) · [Trial peak picture](september/pictures/7a12b5e84c1ba1cfaa3a33654a3fcad07554634cacf2317b57f7eeea7880ef78.jpg)
