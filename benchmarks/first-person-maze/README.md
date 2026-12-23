# Navigating a first-person maze

Harrison Webster’s game gives the player a green exit, WASD movement and two keys for looking around. The camera sits inside the maze. The contest notebook has to decide when a change of view is worth spending a move on. [Original MIT-licensed game](https://github.com/h-webster/3dmaze/tree/728d1e130384368e918598f12696fcb4776f16de) · [Opening photograph](opening.jpg)

On the first one-minute December game, the five-bay release answered all 299 turns. It made 62 movement sequences and never used a look key. Across the 1,196 original pictures, the playable view never contained a contiguous green patch large enough for the referee. No finish was observed. The 9.583 seconds printed alongside the game is the developer’s record. [Camera measurements and controls](december-baseline.json)

The first trial reads how tall the walls look above the floor. It turns when the path ahead is blocked and checks for green across the new view. I froze its notebook before playing a second seed. Course A and B both run for 60 seconds with 1000 × 760 pictures. The first three additional source tests check control eligibility, wall and floor geometry and unreadable scenes. All 647 tests passed. [Source and tests](navigation.patch) · [First-attempt registration](https://github.com/lucronn/sdcp/issues/144)

In the matched December trial, the first picture was byte-identical to the release. The trial walked toward the end wall, then looked right at 7.4 seconds. It made 172 forward and 126 look requests. It missed one of 299 decisions and saw no green exit in its 1,192 delivered frames. Both reports reproduced after downloading the original cameras and notebooks. [Play the ten-second comparison](first-turn.mp4) · [Full December results](december.json) · [Download both original games](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/december-maze.tar.zst)

Reproduce a course with `stage.py SDK CACHE KIT a` or `b`. Use the notebook recorder in `../unfamiliar-paddle/play.py`, the dates and salts in the registration, game `corridor` and `--minutes 1`. The staging script verifies the original game and p5 1.11.11 archives and makes the two library imports local so the organizer can run offline. Run `review.py GAME` to measure the original camera and controls. [Offline staging](stage.py) · [Camera referee](review.py)

February opened with visible end faces in the right wall. December opened with a continuous right wall over the same portion of the picture. In February both first attempts answered all 299 turns. The trial made 175 forward and 124 look requests. Neither version saw green in its 1,196 pictures. At 2.2–3.2 seconds, the trial followed the hallway straight past a visible side opening. [Compare the actual openings](two-openings.jpg) · [February scorecards](february.json) · [Both original February cameras](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/february-maze.tar.zst)

The second trial looks for a side opening on two successive pictures and allows a turn to finish before choosing another. It is frozen for the known February layout and a third, unopened April seed. [Registered notebooks and conditions](https://github.com/lucronn/sdcp/issues/144#issuecomment-7967925620) · [Change from the first trial](side-passage.patch)

## Turning at the pictured side passage

On February, both notebooks opened on the same JPEG. The first changed shared move came at 2.2 seconds (w to ArrowRight). The earlier player answered 299 of 299 decisions and the revision answered 299. Neither saw a green exit in the delivered frames.

On April, both notebooks opened on the same JPEG. The first changed shared move came at 1.4 seconds (ArrowRight to skip). The earlier player answered 299 of 299 decisions and the revision answered 299. Neither saw a green exit in the delivered frames. All 649 installed tests passed. [Full scorecards](side-passage-results.json) · [Original February pair](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/side-passage-february.tar.zst) · [Original April pair](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/side-passage-april.tar.zst)

On the unseen April layout, the trial last moved forward at **10 seconds**. For the remaining 50 seconds it issued **125 right turns** and waited for their pictures. Those turns produced only 17 different views after cropping out the clock. The clearest view showed a wall covering 41.7% of the lower half of the camera. The player required less than 40% to walk forward again. Replaying the downloaded notebook and camera reproduced all 299 decisions. [Clearest original picture](april-best-view.jpg) · [Turn-by-turn check](turn_loop.py) · [Reproduced counts](april-turn-loop.json)

## Walking again after a repeated turn

The two April games shared their first 420 pictures. At 21 seconds the earlier player turned right again. The revision recognized the same walls and walked forward. Over the next three forward commands the red wall grew from 155 to 234 pixels below the horizon. The longest stretch without a forward step fell from **50 to 11 seconds**. On the unopened June layout every one of the 299 decisions and 1,196 pictures matched. Neither player found the exit on either course. [Three camera frames](walking-again.jpg) · [Full comparison](repeated-turns.json) · [April originals](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/turn-sweep-april.tar.zst) · [June originals](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/turn-sweep-june.tar.zst)

The faster reader skips decoding a JPEG when the notebook is already waiting for its last turn to appear. When it needs a picture, it reads the 41 wall columns together. On Mac, median decision CPU for a whole minute of play fell from **560 to 278 ms on April** and **462 to 247 ms on June**. Five alternating process pairs returned the same 598 moves and 397 wall profiles. The reader decoded 201 fewer thumbnails. [April measurements](april-reader-timing.json) · [June measurements](june-reader-timing.json) · [Timing harness](reader_timing.py)

To reproduce the two maze notebooks, unpack the source archive from the packed-lane-motion release. Apply `navigation.patch`, `side-passage.patch` and `sweep-navigation.patch` with `patch -p1`. Build with `python build_submission.py sweep.ipynb`, then apply `faster-columns.patch` and rebuild. Those builds passed 654 and 657 tests respectively. Extract both original game archives into one directory and run `python walk_effect.py DIRECTORY` for the photographed step and per-course comparisons. [Build digests](reader-builds.json) · [Faster practice notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/fast-sweep-1.ipynb)

## Measuring a quarter turn in a first-person maze

The player turned until three familiar views came back. On both the April maze and an unopened July maze, a full turn took **36 input frames**. That gave it a nine-frame quarter turn to check a side passage, walk through it and turn back. It recorded **11 estimated positions on April and 15 on July**. Both runs answered all 299 decisions. Neither found the green exit in one minute. [Watch the 19-second April route](measuring-a-turn.mp4#t=0.1) · [Two original runs, camera checks and estimated paths](survey-results.json)

The right panel of the film draws the player's own estimate. The independent camera check compares the original wall pictures after the sweep and measures head-on approaches to a colored face while the forward key was held. The known April reference is the sweep notebook from the previous trial. The faster version had already reproduced all 299 of its moves. On fresh July the faster reference and new player each ran live. The first full April run answered all 2,999 decisions. Its first minute matched every one of the 299 short-game decisions and all 1,196 short-game pictures. The camera showed no green exit during the ten minutes. [Original April cameras and notebooks](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/survey-april.tar.zst) · [Original July cameras and notebooks](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/survey-july.tar.zst)

Apply `measured-turns.patch` to the faster column-reader source to build the tested notebook. The patch rebuilt it byte for byte and its 660 installed tests passed. `survey_review.py RECORDING` checks the photographed turn and forward approaches. `survey_route.py SOURCE NOTEBOOK RECORDING` reproduces every requested control and the local coordinate estimates. [Notebook and registration](survey-build.json) · [Source patch](measured-turns.patch)

## A distant wall and a missed frame

On April an eight-frame walk made the same gray wall grow from 35 to 39 pixels below the horizon. All three central columns changed together across the original photographs. The survey player mistook this for a stationary view. On the recorded camera its correction matched the first 180 decisions, then chose a different passage at 36.2 seconds.

The revised notebook's **first live April run missed the 0.4-second decision**. Its first two camera samples showed the opening twice. It never recognized the rotation, issued 45 right turns and took no forward step. On July it answered all 299 decisions and estimated 21 distinct positions, compared with 15 previously. Neither first attempt saw the green exit. [Complete matched runs and original walk](distant-wall-results.json) · [April archive](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/distant-wall-april.tar.zst) · [July archive](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/distant-wall-july.tar.zst)

The next frozen trial accepts a later sequence of returning walls when the opening camera is delayed. It also checks corridor width using both side walls. The previous reader estimated a 0.503-unit gap in July's thumbnail. The gap disappeared in the full-size picture. Measuring the side walls instead gave **0.999, 0.999 and 0.987** units at 480, 720 and 1,000 pixels wide. Those units measure depth relative to the pictured wall height. [All measured photographs and dimensions](wall-widths.json) · [Source and tests](wall-projection.patch) · [August trial registration](https://github.com/lucronn/sdcp/issues/144#issuecomment-7968694052)

At 27.4 seconds in the two original July games, both notebooks walked for six frames. The photographed wall grew from 46 to 51 pixels across five columns. At 28.0 seconds the earlier notebook turned left and the revised one turned right. The actual cameras diverged 0.3 seconds later. Repeating the older April trial reproduced the missed 0.4-second slot and its 45 right turns. [Five-column measurement and April repeat](distant-walk-july-check.json)

## Checking the original pixels on a distant return

At 51.4 seconds in the optical April game, the player walked back out of a dead end. Across five adjacent columns the far wall grew from **24 to 27 pixels** in the original camera. Its central color stayed the same. At thumbnail resolution the player treated the view as stationary and abandoned its route at 52.2 seconds.

A new trial keeps the earlier JPEG for one pending distant walk. It checks a narrow strip of the original two pictures only if the ordinary readings would dismiss the movement. On the original April input it repeated 260 decisions, then accepted the displacement and continued exploring. All 665 tests passed. The first live comparison uses April and August. [Original frame-by-frame measurements](original-return.json) · [Change and boundary tests](original-strip.patch) · [Registered notebook](original-strip-build.json)

## Checking maze movement on three layouts

The player measured walking distance from the two side walls. April went from 0 to 18 accepted forward steps. The revision answered 299 of 299 decisions. July went from 20 to 12 accepted forward steps. The revision answered 299 of 299 decisions. August went from 0 to 0 accepted forward steps. The revision answered 299 of 299 decisions. The three revised cameras contained no green exit. The step counts describe the player's own route estimate.

The earlier survey also played the full ten-minute April clock. It answered 2,999 of 2,999 decisions and recorded 0 action errors. The first minute shared 299 identical decisions and 1,196 identical pictures. Its camera never showed the exit. [All recorded results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/optical-games.json) · [Three-resolution measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/wall-widths.json) · [Original games and notebooks](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-practice)

### Starting with no floor in view

August opened facing a red and gray wall. The earlier player waited for an entire minute. The next trial turns in place to look for a visible floor and an open passage. Its notebook rebuilt byte for byte from the five-column version and passed 667 tests. [Rebuild patch](look-for-floor.patch) · [Notebook identity and registered test](lookout-build.json) · [Independent camera check](seek_floor.py)

## Following a distant wall out of an April dead end

At 52.2 seconds the older maze player lost its place. Looking at five columns of the original picture showed that it had moved. The same far wall grew from 24 to 27 pixels. The new player kept its route and walked farther. At 58.4 seconds a second walk grew the wall from 32 to 35 pixels.

April went from 18 to 22 forward movements recognized in one minute. August opened facing a wall and both players stood still. Each revised run answered 299 of 299 decisions, recorded zero action errors and never saw the exit. [Photographs and results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/original-strip-games.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-practice)

## Turning away from the wall in the August maze

The earlier player spent its whole minute facing a wall. The game gave the revised player the same opening. Turning brought the floor into view after one second. It walked at 7.8 seconds. The same wall grew from 110 to 126 pixels. The player answered 297 of 299 decisions, missed 2 and recorded 0 action errors. Its camera never showed the exit. [Watch the two players](turning-away-from-a-wall.mp4#t=0.1) · [Both camera checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-look-august.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/first-look-august.tar.zst)

## Testing the August maze change on an unopened September course

Earlier player answered 297 of 299 turns and recorded 0 action errors. The first photographed approach began at 8.8 seconds. Its camera never showed the exit. Revised player answered 299 of 299 turns and recorded 0 action errors. The first photographed approach began at 7.6 seconds. Its camera never showed the exit. [Matched pictures and moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-look-september.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/first-look-september.tar.zst)

### Recognizing a side wall before turning toward it

Across four frozen maze recordings, 55 later turns faced a wall the earlier camera had already shown. All seven original-image columns agreed in all 55 direct views. The candidate rebuilt from the released river source, passed 671 tests and replayed all 2,991 July river decisions unchanged. The registered August and October games measure the time it takes to reach the same pictured junction. [Camera checks](later-side-views.json) · [Reproduce the later views](later_walls.py) · [Build and registration](remembered-build.json) · [Patch against the selected release](navigation-from-river.patch)

## Reaching the same August maze junction 11 seconds earlier

The two players followed the same first 22 steps. The camera matched at 16 arrivals. On step 21, the earlier player arrived at **57.4 seconds** and the player that remembered the side walls arrived at **46.4 seconds**.

In one minute, the players recorded 22 and 28 forward steps. The revised player passed over 15 side checks, missed 1 decision, and recorded 0 action errors. Neither camera showed the green exit. Five alternating replay pairs put the earlier player at 376 ms of decision CPU and the revised player at 421 ms for their respective minutes. [Watch the two arrivals](remembering-the-wall.mp4#t=0.1) · [Pictures, decisions and timings](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/remembering-walls-august.json) · [Both full first-minute recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/remembered-august.tar.zst)

## Ten minutes in the July maze

The ten-minute July game delivered 11,996 pictures. The player answered 2,999 of 2,999 turns and recorded 0 action errors. The camera never showed the green exit. The first minute shared 299 matching decisions and 1,196 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-survey-july.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-survey-july.tar.zst)

## Reaching the same October maze junction 22.4 seconds earlier

The two players followed the same first 22 steps. The camera matched at 19 arrivals. On step 21, the earlier player arrived at **57 seconds** and the player that remembered the side walls arrived at **34.6 seconds**.

In one minute, the players recorded 22 and 34 forward steps. The revised player passed over 22 side checks, missed 0 decisions, and recorded 0 action errors. Neither camera showed the green exit. Five alternating replay pairs put the earlier player at 465 ms of decision CPU and the revised player at 448 ms for their respective minutes. [Watch the two arrivals](october-junction.mp4#t=0.1) · [Pictures, decisions and timings](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/remembering-walls-october.json) · [Both full first-minute recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/remembered-october.tar.zst)

## Ten minutes following distant walls in April

The ten-minute April game delivered 11,988 pictures. The player answered 2,997 of 2,999 turns and recorded 0 action errors. The camera showed green in 92 frames and the completion card displayed **2:38.750**. [Verified finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-maze-finish.json) The first minute shared 142 matching decisions and 130 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-strip-april.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-strip-april.tar.zst)

## First verified first-person maze finish

The five-column player found the green exit in the April maze. The game printed **2:38.750** for both its time and its new high score. On the organizer clock, green first appeared at 139.2 seconds. The finish screen appeared at 143.8 seconds. A fresh download reproduced the green approach, three consecutive result frames and the printed time. The ten-minute recording had two missed decisions and zero action errors.

The original notebook sent 2,281 more forward commands after winning. The result-screen revision reproduced all 716 decisions before the finish and waited on all 2,281 remaining turns in the same recorded game. The combined notebook rebuilt and passed 673 tests. [Watch the finish](first-finish-april.mp4#t=0.1) · [Score and replay](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-maze-finish.json) · [Full original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-strip-april.tar.zst)

### Scoring a finished maze recording once per distinct picture

On April, 11,988 delivered frames contained 2,868 distinct JPEGs. Reusing the verified color count for each identical image reduced median referee CPU from **31.7 to 7.6 seconds** across two runs per version. The score, first green frame, controls and missed decisions all matched. The August control with 1,188 distinct images also matched. [Measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/review-cpu.json) · [Timing harness](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/review_timing.py)

## Ten minutes after looking for a passage in August

The ten-minute August game delivered 11,984 pictures. The player answered 2,996 of 2,999 turns and recorded 0 action errors. The camera showed green in 21 frames. Arrival requires a finish check. The first minute shared 134 matching decisions and 414 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-first-look-august.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-first-look-august.tar.zst)

## Floor-seeking player finishes the August maze in 3:25.500

The game printed **3:25.500** after the player reached green. The first green patch appeared at 189.5 seconds on the organizer clock, and the results screen arrived at 190.55 seconds. The full camera download reproduced the finish and both printed times. The player sent 2,045 further forward controls on the results screen. The organizer delivered 2,996 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-lookout-f-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-lookout-f-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-first-look-august.tar.zst)

## The full August maze with remembered side walls

The ten-minute August game delivered 11,960 pictures. The player answered 2,990 of 2,999 turns and recorded 0 action errors. The camera never showed the green exit. The first minute shared 165 matching decisions and 114 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-august.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-august.tar.zst)

## Side-wall player on the full August maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,990 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-f-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-august.tar.zst)

## The full October maze with remembered side walls

The ten-minute October game delivered 11,984 pictures. The player answered 2,996 of 2,999 turns and recorded 0 action errors. The camera showed green in 22 frames. Arrival requires a finish check. The first minute shared 170 matching decisions and 122 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-october.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-october.tar.zst)

## Side-wall player finishes the October maze in 3:18.900

The game printed **3:18.900** after the player reached green. The first green patch appeared at 182.85 seconds on the organizer clock, and the results screen arrived at 183.95 seconds. The full camera download reproduced the finish and both printed times. The player sent 2,078 further forward controls on the results screen. The organizer delivered 2,996 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-remembered-h-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-h-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-october.tar.zst)

## Original player on the full December maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,989 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-a-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/original-full-december.tar.zst)

## Checking post-win controls in a live April maze game

Earlier player had 0 green frames and no verified finish. It missed 16 decisions and recorded 0 action errors. Result-aware player finished in **2:00.550** on the game clock and sent **0** further movement commands. It missed 0 decisions and recorded 0 action errors. After replaying the completed round, a different real opening camera made the same player turn to find the floor. [Watch the revised finish](result-aware-april.mp4#t=0.1) · [Both scorecards](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/live-result-screen.json) · [Both complete recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/wait-after-winning-april.tar.zst)

## Measuring a walk from five pixels of wall growth

In the December maze the earlier player measured its walking speed after three movement frames. In the original image the far wall had grown from 24 to 25 pixels. The revision waited until all seven sampled columns reached 29 pixels. That took 21 movement frames. The original pictures and input receipts reproduced both measurements after download. [Watch the measurement](measuring-the-walk.mp4) · [Read the native pixel counts](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/december-walking-scale.json) · [Original images and control receipts](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/december-walking-scale.tar.zst)

## Original player on the full February maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,985 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-b-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/original-full-february.tar.zst)

## Release-aware player finishes the August maze in 2:40.700

The game printed **2:40.700** after the player reached green. The first green patch appeared at 144.65 seconds on the organizer clock, and the results screen arrived at 145.75 seconds. The full camera download reproduced the finish and both printed times. It waited on all 2,269 remaining decisions. The organizer delivered 2,994 of 2,999 decisions and recorded 0 action errors. [Watch the camera and route together](august-camera-and-map.mp4#t=0.1) · [Watch the finish](full-settled-f-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-settled-f-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/august-after-turn-release.tar.zst)

The 19-second replay pairs the game camera with the route the player estimated as it walked. It recorded 78 walks. On the same August layout its earlier winning time was 3:25.500, 44.8 seconds slower. [Replay verification](august-route-replay.json)

## Both maze notebooks pass the Ubuntu stock games

Side-wall player passed 671 tests and both notebook save layouts. It matched 596 of 596 controls and 596 pictures across the four stock games. [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51180129044) Result-aware player passed 673 tests and both notebook save layouts. It matched 596 of 596 controls and 596 pictures across the four stock games. [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51181845622) [Side-wall report](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/remembered-walls/native-stock.json) · [Result-aware report](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/result-screen/native-stock.json)

## Waiting for a turn to finish on the August maze

The original player issued 2 movement commands while a prior key was still held during mapped navigation. The revision did this 0 times. It waited on a held key at 1 decisions and compared 11 pairs of pictures after delayed movement. The earlier route recorded 31 accepted steps and the revised route recorded 78. The game printed 2:40:700 on the result. The organizer delivered 2,994 of 2,999 decisions, with 0 action errors. [Original cameras and outcome](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970105117) · [Both route reports](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/august-turn-release.json)

The August winner waited on all **2,269** turns after the result appeared. It passed 677 tests and both save layouts on Ubuntu. All 596 stock-game controls and 596 pictures matched the selected river release. [Ubuntu verification](https://github.com/lucronn/sdcp/actions/runs/51184302050) · [Stock reports](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/turn-release/native-stock.json)

## Calibrated player on the full December maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,995 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-rotation-a-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-passage-december.tar.zst)

## Playing the first-person maze on native Ubuntu

April delivered 899 of 899 decisions and recorded 0 action errors. Its camera had 0 green frames and no verified finish. October delivered 1199 of 1199 decisions and recorded 0 action errors. Its camera had 0 green frames and no verified finish. [Runner](https://github.com/lucronn/sdcp/actions/runs/51184992210) · [Scores and camera verification](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/ubuntu-practice.json) · [Both original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/ubuntu-april-october-51184992210.tar.zst)

The April course used the same seed on Mac and Ubuntu, yet the very first cameras differed before either player moved. The Mac faced a red wall 111 pixels high. Ubuntu faced a corridor with a gray end wall 24 pixels high. The two wall edges differed by at least eight pixels in 154 of 600 columns. In October all 600 opening wall edges agreed within two pixels. These camera checks describe the opening view only. [See the two April starts](april-before-input.png) · [Measurements from the original cameras](original-cross-host-openings.json)

## Turn-release player finishes the October maze in 3:17.900

The game printed **3:17.900** after the player reached green. The first green patch appeared at 181.85 seconds on the organizer clock, and the results screen arrived at 182.95 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 1,198 of 1,199 decisions and recorded 0 action errors. [Watch the finish](settled-h-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/settled-h-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/turn-release-october.tar.zst)

## Checking the August fix on the October maze

The revised player finished October in **3:17.900**. It sent 0 controls on the result screen. The earlier side-wall notebook finished this layout in 3:18.900. The same revised notebook finished August in 2:40.700 and waited on all 2,269 remaining decisions. [Both October camera comparisons](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/turn-release-october-transfer.json) · [Full October result](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970292321) · [Watch the August finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-settled-f-finish.mp4)

## Calibrated player on the full February maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-rotation-b-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-passage-february.tar.zst)

## Checking the later width measurement on both original mazes

On December the turn-release control estimated 3 forward steps in its first minute and the revised notebook estimated 12. The revised ten-minute game had no verified finish. On February the turn-release control estimated 23 forward steps in its first minute and the revised notebook estimated 23. The revised ten-minute game had no verified finish. [Full scores and photographed arrivals](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width-original-courses.json) · [Original openings and controls](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/turn-release-original-openings.tar.zst) · [December distance measurement](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/measuring-the-walk.mp4)

## Measuring a step the distant wall barely shows

On Ubuntu, the April player walked the same stretch twice. The before-and-after game pictures outside the timer matched exactly between the two walks. Each time the distant wall grew by just one pixel, from 26 to 27. A nearer wall grew from 77 to 95 pixels. In October the same check found a nearer wall growing from 72 to 81 pixels. The revised reader recognized both walks and counted none of the 471 recorded turns as a forward step. [Watch the 10-second replay](nearer-wall/ubuntu-walks.mp4#t=0.1) · [Measurements](nearer-wall/measurements.json) · [Native Ubuntu test](https://github.com/lucronn/sdcp/actions/runs/51188406264)

## Return-view player finishes the December maze in 3:19.250

The game printed **3:19.250** after the player reached green. The first green patch appeared at 183.1 seconds on the organizer clock, and the results screen arrived at 184.3 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-return-a-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-return-a-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/recheck-pictured-width-december.tar.zst)

## Return-view player finishes the February maze in 1:34.950

The game printed **1:34.950** after the player reached green. The first green patch appeared at 74.2 seconds on the organizer clock, and the results screen arrived at 80 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-return-b-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-return-b-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/recheck-pictured-width-february.tar.zst)

## Nearer-wall mac player finishes the April maze in 2:00.550

The game printed **2:00.550** after the player reached green. The first green patch appeared at 100.95 seconds on the organizer clock, and the results screen arrived at 105.6 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 899 of 899 decisions and recorded 0 action errors. [Watch the finish](native-wall-c-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/native-wall-c-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-mac.tar.zst)

## Revisiting the photographed walls on both original mazes

December used 1 additional looks and established a width from the returning sides. The route estimated 105 steps. The game printed **3:19.250**. [Original camera and score](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970528794) February used 1 additional looks and established a width from the returning sides. The route estimated 41 steps. The game printed **1:34.950**. [Original camera and score](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970536252) [Both complete route records](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/return-view-full-courses.json)

## One notebook finishes both original mazes

The previous notebook timed out on both ten-minute layouts. This one took one extra look at each opening to measure how wide the passage was. It finished December in **3:19.250** and February in **1:34.950**. The two game cameras and the routes it estimated play side by side. Across both runs, the organizer delivered 5,997 of 5,998 decisions and recorded zero action errors. The player waited on all 4,678 decisions after the finishes. [Watch both runs in 21 seconds](returning-width/both-original-mazes.mp4#t=0.1) · [Verify the scores and original camera archives](returning-width/both-original-mazes.json) · [Native Ubuntu retest](https://github.com/lucronn/sdcp/actions/runs/51189217801)

## Checking a walk against a nearer wall on native Ubuntu

April delivered 899 of 899 decisions and recorded 0 action errors. Its map recorded 74 walks, compared with 2 on the first Ubuntu run. Its camera had 0 green frames and no verified finish. October delivered 1199 of 1199 decisions and recorded 0 action errors. Its map recorded 27 walks, compared with 47 on the first Ubuntu run. Its camera had 0 green frames and no verified finish. [Runner](https://github.com/lucronn/sdcp/actions/runs/51188406264) · [Scores and camera verification](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/nearer-wall/ubuntu-practice.json) · [Both original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-october-51188406264.tar.zst)

The earlier and revised Ubuntu runs began with byte-identical pictures on each course. The revised notebook also passed all 677 tests and both save layouts on Ubuntu. All 596 stock-game controls and 596 pictures matched the selected river notebook. [Native stock check](nearer-wall/native-stock.json) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51188626669)

## Download the notebook that finished December and February

The same notebook finished both original mazes. Its public source download rebuilt the notebook byte for byte and passed all 683 tests. On Ubuntu its four stock games kept all 596 controls and pictures, and both organizer save layouts passed. [Download the contest notebook and source](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-pair) · [Watch both finishes](https://github.com/lucronn/sdcp/blob/794560997ef93b550c5e0010b14ca6e095be745f/benchmarks/first-person-maze/returning-width/both-original-mazes.mp4) · [Download verification](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width/download.json)

## Returning-width player finishes the November maze in 3:31.550

The game printed **3:31.550** after the player reached green. The first green patch appeared at 193.15 seconds on the organizer clock, and the results screen arrived at 196.6 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-return-i-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-return-i-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/november-first-return.tar.zst)

## Turn-release player finishes the November maze in 3:31.750

The game printed **3:31.750** after the player reached green. The first green patch appeared at 193.35 seconds on the organizer clock, and the results screen arrived at 196.8 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-settled-i-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-settled-i-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/november-first-settled.tar.zst)

## Playing both original ten-minute mazes on Ubuntu

December finished in **4:12.300** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. February finished in **3:23.500** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. [Watch the February finish](returning-width/ubuntu-february-finish.mp4) · [Watch the December finish](returning-width/ubuntu-december-finish.mp4) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51189217801) · [Scores and replay checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width/ubuntu-original-courses.json) · [Original December camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-width-december-ubuntu-51189217801.tar.zst) · [Original February camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-width-february-ubuntu-51189217801.tar.zst)

December matched within two pixels in 449 of 600 wall-edge columns across the two hosts. February matched within two pixels in 491 of 600 wall-edge columns across the two hosts. The first pictures arrived at 0.05 seconds, before either notebook could act. [Original opening measurements](returning-width/native-opening-comparison.json) · [Stock and save checks](https://github.com/lucronn/sdcp/actions/runs/51189222453)

## Comparing both maze players on an unopened November layout

The August winner finished in **3:31.750**, with 2,998 delivered decisions and 0 action errors. The December winner finished in **3:31.550**, with 2,999 delivered decisions and 0 action errors. The original opening pictures matched. [Both first attempts](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/november-first-comparison.json)

## Selecting the notebook that finished both original mazes

The selected notebook finished December **4:12.300**, February **3:23.500** on native Ubuntu. It rebuilt from the publicly downloaded source, passed 683 installed tests, matched 596 controls and pictures across the four stock games, and passed both organizer save layouts. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-pair) · [Native practice cameras](https://github.com/lucronn/sdcp/actions/runs/51189217801) · [Selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width/selected.json)

## Following the native April maze for ten minutes

April had 0 green camera frames and timed out. The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. During the original three-minute window, 899 of 899 shared controls and 3596 of 3596 shared camera frames matched the first short game. [Runner](https://github.com/lucronn/sdcp/actions/runs/51190294478) · [Scores and replay checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/nearer-wall/full-april-ubuntu.json) · [Original April camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-ubuntu-51190294478.tar.zst)

## Why the April maze player kept revisiting the same ground

The April notebook last reached a new estimated location at **4:37**. It walked each of its 68 known connections at least six times. All 2,999 original decisions replayed. In six of the 140 directions it marked closed, the camera showed an opening across at least half the view. At 50.2 seconds the revised notebook takes one short step to the right where the original turned away. [Two original pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/original-closed-directions.jpg) · [All six measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/original-closures.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-ubuntu-51190294478.tar.zst) · [First changed decision](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/original-choice.json)

## Checking a faster way to read the maze floor

December used **15.2% less decision CPU** across five paired replays. The 95th percentile moved from 1.998 to 1.704 ms. February used **3.5% less decision CPU** across five paired replays. The 95th percentile moved from 0.024 to 0.035 ms. All 5,997 recorded controls and all 334 depth readings stayed identical. February missed the 10% CPU reduction and 5% tail limit, so the current release stays selected. [December samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-range/december-mac.json) · [February samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-range/february-mac.json)

## Reading only the known lower playfield in the maze

December returned 211 bounded crops. Every cropped pixel matched the full thumbnail. Median decision CPU across five alternating pairs went from 1242.8 to 861.5 ms for the whole game. The 95th percentile went from 4.138 to 2.452 ms. [All December samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/december-mac.json) February returned 81 bounded crops. Every cropped pixel matched the full thumbnail. Median decision CPU across five alternating pairs went from 604.9 to 487.9 ms for the whole game. The 95th percentile went from 0.106 to 0.112 ms. [All February samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/february-mac.json) Both Mac games met the fixed CPU and tail targets. All 5,997 recorded decisions and 334 depth readings matched the selected notebook.

## The part of a maze picture the notebook actually reads

The contest still supplies the original JPEG. Once the reader has located the maze, it asks for the lower playfield, returning **41,760 pixels** from a 175,200-pixel thumbnail. This nine-second replay shows six of the 81 real crop requests on the winning February camera. All 81 returned exactly the corresponding full-thumbnail pixels and all 2,998 decisions replayed unchanged. Across five paired Mac replays, total decision CPU fell 30.7% on December and 19.3% on February. [Original frames and crop coordinates](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/february-floor-film.json) [Watch the game cameras](floor-crop/february-floor.mp4#t=0.1)

## Stepping sideways at the April doorway

The doorway notebook finished in **1:51.950**. Its camera saw green in 124 frames. It recorded 36 walks across 30 estimated locations. All 2,999 recorded decisions reproduced, with 0 missed slots and 0 action errors. The first 1,004 camera frames matched the earlier game. At 50.2 seconds it stepped right for three frames. The camera showed 108 more pixels of open passage, and its next forward move brought the end wall 109 pixels closer to the bottom of the picture. [Full measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/candidate-ubuntu-april.json) · [Original game camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/center-doorway-april-ubuntu-51193333687.tar.zst) · [Native runner](https://github.com/lucronn/sdcp/actions/runs/51193333687) [Watch the game cameras](center-doorway/april-doorway.mp4#t=0.1)

## Measuring the maze floor reader on native Ubuntu

December used **14.5% less decision CPU**. The 95th percentile moved from 5.493 to 4.575 ms, with all 2,998 actions unchanged. February used **14.2% less decision CPU**. The 95th percentile moved from 4.115 to 3.453 ms, with all 2,998 actions unchanged. The 684-test suite, both organizer save layouts and the four stock games passed on Ubuntu. The locally measured February camera missed the preregistered target, so the selected notebook stays in place. [Native scores and samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-range/ubuntu.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51194215000)

## Nearer-wall player finishes the March maze in 1:19.450

The game printed **1:19.450** after the player reached green. The first green patch appeared at 63.3 seconds on the organizer clock, and the results screen arrived at 64.5 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,988 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-native-wall-j-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-native-wall-j-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-native-wall.tar.zst)

## Center-doorway player finishes the March maze in 1:19.450

The game printed **1:19.450** after the player reached green. The first green patch appeared at 63.3 seconds on the organizer clock, and the results screen arrived at 64.5 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,993 of 2,999 decisions and recorded 0 action errors. [Watch the finish](full-doorway-j-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-doorway-j-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-doorway.tar.zst)

## From the blocked April doorway to the finish screen

Both notebooks faced the same wall. At 50.2 seconds the earlier one turned left. The revised one stepped right and saw a way through. The second excerpt shows the green exit and the game's printed time of **1:51.950**. The earlier notebook kept walking until the ten-minute limit. Both excerpts play at the organizer's original 20 frames per second. [Camera and timing record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/doorway-and-finish.json) · [Both native runs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/candidate-ubuntu-april.json) [Watch the game cameras](center-doorway/april-doorway-and-finish.mp4#t=0.1)

## Checking the released maze notebook on native April

The selected notebook timed out after ten minutes. Its camera saw green in 0 frames. It recorded 2 walks across 2 estimated locations. All 2,999 recorded decisions reproduced, with 0 missed slots and 0 action errors. [Full measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/selected-ubuntu-april.json) · [Original game camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-width-april-ubuntu-51193374504.tar.zst) · [Native runner](https://github.com/lucronn/sdcp/actions/runs/51193374504)

## Two first attempts at the unopened March maze

Earlier notebook finished in **1:19.450**, with 2,988 recorded decisions, 11 missed slots and 0 action errors. [Original earlier notebook camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-native-wall.tar.zst) Doorway notebook finished in **1:19.450**, with 2,993 recorded decisions, 6 missed slots and 0 action errors. [Original doorway notebook camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-doorway.tar.zst) The two first attempts matched on 2,982 of 2,982 shared controls and 11,928 of 11,928 shared frames. The doorway notebook used 0 sideways controls. [Scores and original camera checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/march-first-attempts.json)

## Checking the exact lower playfield crops on native Ubuntu

December used **43.8% less decision CPU**. The 95th percentile moved from 5.362 to 2.649 ms, with all 2,998 actions unchanged. February used **49.0% less decision CPU**. The 95th percentile moved from 6.118 to 2.587 ms, with all 2,998 actions unchanged. The 685-test suite, both organizer save layouts and the four stock games passed on Ubuntu. [Native scores and samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/ubuntu.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51195169480)

## Running the combined maze player on three earlier cameras

April's Ubuntu camera first changed the decision at 10.6 seconds. The recorded notebook chose to turn left for 9 frames. The combined player chose to turn right for 9 frames. All 2,999 decisions on the December Mac camera were unchanged. All 2,998 decisions on the February Mac camera were unchanged. After the first changed decision the rest of that recording still follows the original player. [Original choices and camera hashes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/earlier-cameras.json)

## Timing the combined player on the same two winning routes

December used **25.9% less decision CPU** for the same 2,999 moves and waits. The 95th percentile went from 1.621 to 1.051 ms. It met the registered limits. [Five paired measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/same-route-december.json) February used **20.2% less decision CPU** for the same 2,998 moves and waits. The 95th percentile went from 0.027 to 0.019 ms. It met the registered limits. [Five paired measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/same-route-february.json) Both modes used the same notebook, images and recorded route. [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/crop_on_same_route.py)

## Playing both original mazes with a smaller floor view

December finished in **4:12.300** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. Compared with the selected native notebook, 2,998 of 2,998 shared controls and 11,992 of 11,992 shared pictures were identical. February finished in **3:23.500** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. Compared with the selected native notebook, 2,998 of 2,998 shared controls and 11,992 of 11,992 shared pictures were identical. [Watch the February finish](floor-crop/ubuntu-february-finish.mp4) · [Watch the December finish](floor-crop/ubuntu-december-finish.mp4) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51195902856) · [Scores and replay checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/ubuntu-original-courses.json) · [Original December camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/floor-crop-december-ubuntu-51195902856.tar.zst) · [Original February camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/floor-crop-february-ubuntu-51195902856.tar.zst)

## Selecting the notebook that reads a smaller maze picture

The selected contest notebook finished December in **4:12.300** and February in **3:23.500** on Ubuntu. It sent no input after either finish. Reading the lower playfield kept every decision in the original-camera replays. On Mac, total decision CPU fell 30.7% in December and 19.3% in February. On Ubuntu, total decision CPU fell 43.8% in December and 49.0% in February. The public source rebuilt the notebook byte for byte and passed 685 tests. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/exact-maze-floor-crop) · [Selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/selected.json)

## Timing the two April opening requests

Original survey returned its first move in **65.5 ms**. 1.4 ms prepared the request, 1.6 ms reached the player, 61.8 ms ran the player and 0.6 ms returned the reply. The next delivered decision was frame 8. Distant-wall revision returned its first move in **70.8 ms**. 1.8 ms prepared the request, 1.8 ms reached the player, 66.7 ms ran the player and 0.5 ms returned the reply. The next delivered decision was frame 8. Both cameras reproduced the disputed forward walk. The earlier player turned left and the revised one turned right at 36.2 seconds, before their camera pictures diverged. [Rejoined clocks and cameras](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/timed-distant-april.json) · [Both original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/clocked-april-round-trips.tar.zst)

## Finding the maze borders on the first picture

December's first decision used **31.3 → 19.5 ms** of median CPU (37.8% less) across ten fresh-process pairs. All 2,999 prospective decisions matched the preceding notebook. [Samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/december-first.json) February's first decision used **29.5 → 16.7 ms** of median CPU (43.4% less) across ten fresh-process pairs. All 2,998 prospective decisions matched the preceding notebook. [Samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/february-first.json) April's first decision used **35.3 → 19.6 ms** of median CPU (44.4% less) across ten fresh-process pairs. All 2,999 prospective decisions matched the preceding notebook. [Samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/april-first.json) The compared players received the same original camera. The separate organizer clocks measure when the reply actually returns. [See exactly which opening pixels were checked](opening-bounds/first-picture.jpg) · [Pixel counts and bounds](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/first-picture.json)

## Timing the first real reply on six April starts

All six 15-second organizer attempts ran. 3 of the three pairs received identical opening pictures and returned identical first moves. On those matched pairs the median first reply went from **64.9 to 54.2 ms**. Time inside the player went from 62.6 to 51.8 ms. The old notebook received the next scheduled decision in 3 of 3 attempts and the revised one in 3 of 3. The revised first reply was faster in 2 of 3 pairs. In pair 2 it went from 56.2 to 106.6 ms. [Each request, reply and later control](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/first-reply-april.json) · [Six original organizer recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/six-april-opening-clocks.tar.zst)

## Timing both camera readers on the actual April route

April used **12.2% less decision CPU** for the same 2,999 moves and waits. The 95th percentile went from 0.783 to 0.876 ms. It missed the registered limits. [Five paired measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/same-route-april.json) Both modes used the same notebook, images and recorded route. [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/crop_on_same_route.py)

## Checking the combined maze notebook against the stock games

On native Ubuntu, the combined notebook passed 693 tests, both organizer save layouts, and all four stock games. Each of the 596 controls and each of the 596 camera pictures matched the released notebook. The packaged source also reproduced all 2,991 river decisions and 2,093 minefield decisions across seven boards. [Restored measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/compatibility.json) · [Native organizer](https://github.com/lucronn/sdcp/actions/runs/51197680020)

## First attempts on the unopened May maze

Lower-crop player timed out after ten minutes, with 0 green camera frames. It answered 2,998 decisions, missed 1 slots and recorded 0 action errors. [Original lower-crop player camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/floor-crop-may-ubuntu-51197671059.tar.zst) Combined player timed out after ten minutes, with 0 green camera frames. It answered 2,998 decisions, missed 1 slots and recorded 0 action errors. [Original combined player camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-may-ubuntu-51197675747.tar.zst) Every shared control matched. [Opening pictures and complete controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/may-first-attempts.json)

## One notebook on three full native maze clocks

December finished in **4:23.300** and sent 0 controls afterward. The organizer recorded 2,999 decisions, 0 missing slots and 0 action errors. [Original December camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-december-ubuntu-51197306519.tar.zst) [Watch the December finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/december-finish.mp4) On Mac, the two December width estimates differed by 5 floating-point steps. [A second Ubuntu host reproduced every native field exactly](https://github.com/lucronn/sdcp/actions/runs/51200014541). February finished in **3:23.300** and sent 0 controls afterward. The organizer recorded 2,999 decisions, 0 missing slots and 0 action errors. [Original February camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-february-ubuntu-51197306519.tar.zst) [Watch the February finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/february-finish.mp4) April finished in **1:52.150** and sent 0 controls afterward. The organizer recorded 2,999 decisions, 0 missing slots and 0 action errors. [Original April camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-april-ubuntu-51197306519.tar.zst) [Watch the April finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/april-finish.mp4) [All three comparisons](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/three-native-courses.json) · [Native games](https://github.com/lucronn/sdcp/actions/runs/51197306519) [Watch the game cameras](doorway-floor-crop/april-finish.mp4#t=0.1)

## Selecting one notebook for the December, February and April mazes

The combined notebook is the selected release. Its public source rebuilt it byte for byte and passed 693 tests. December finished in **4:23.300**. February finished in **3:23.300**. April finished in **1:52.150**. [Full selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/selected.json) · [May transfer](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/may-first-attempts.json) · [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/three-first-person-mazes)

## Reading the space beside the May doorway

In the May game, the released notebook turned left at 12.8 seconds. On exactly that picture the revised notebook asks for a three-frame step to the right. The wall recedes across 22 consecutive columns, leaving open floor across 315 of the 600 camera columns. [Original picture and measured edge](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-edge.jpg) December kept every one of its 2,999 recorded decisions. February's first change came at 176.8 seconds. April's first change came at 48 seconds. [All four original recordings and choices](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/earlier-cameras.json)

## Measuring the first maze decision on native Ubuntu

December went from 81.2 to 50.7 ms of first-decision CPU across ten fresh-process pairs (37.6% less). February went from 59.3 to 35.7 ms of first-decision CPU across ten fresh-process pairs (39.8% less). April went from 59.0 to 35.0 ms of first-decision CPU across ten fresh-process pairs (40.7% less). Both save layouts, the four stock games and the 695-test candidate suite passed. [All native samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/ubuntu.json) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51199096583)

## Three full games with the faster opening reader

December finished in **4:23.300**, with 0 controls after the result. The first reply on the matching request went from 97.6 to 86.6 ms. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-december-ubuntu-51199585873.tar.zst) February finished in **3:23.300**, with 0 controls after the result. The first reply on the matching request went from 97.8 to 119.3 ms. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-february-ubuntu-51199585873.tar.zst) April finished in **1:52.150**, with 0 controls after the result. The first reply on the matching request went from 118.0 to 73.0 ms. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-april-ubuntu-51199585873.tar.zst) [First requests, complete control comparisons and game results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/three-native-games.json) · [Ubuntu clocks](https://github.com/lucronn/sdcp/actions/runs/51199585873) [Watch the game cameras](opening-bounds/april-finish.mp4#t=0.1)

## Verifying the notebook used for the faster opening reader

The packaged source rebuilt the exact notebook used in all three live games. It passed 695 tests, reproduced 5,084 earlier river and minefield controls, and matched all 596 stock controls and their pictures. [Package and three game outcomes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/tested-package.json) · [Recorded clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/three-native-games.json)

## Selecting the faster opening reader after the three full games

The opening reader is now the selected notebook. Its public package rebuilt byte for byte and passed 695 tests. December finished in **4:23.300**. February finished in **3:23.300**. April finished in **1:52.150**. [Matched first requests and both full game clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/three-native-games.json) · [Selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/selected.json) · [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/faster-first-maze-picture)

## Timing every decision with the faster opening reader

On the December game, total CPU for all 2,999 decisions went from **891.1 to 834.2 ms** (6.4% less). The 95th percentile went from 2.279 to 2.271 ms. [Five pairs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/whole-december.json) On the February game, total CPU for all 2,999 decisions went from **376.4 to 351.2 ms** (6.7% less). The 95th percentile went from 1.152 to 1.098 ms. [Five pairs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/whole-february.json) On the April game, total CPU for all 2,999 decisions went from **403.5 to 392.9 ms** (2.6% less). The 95th percentile went from 1.015 to 0.956 ms. [Five pairs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/whole-april.json) Each pair replayed identical camera pictures on the Mac. [Whole-game method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor_range_timing.py)

## Checking the sloping-doorway notebook against the stock games

On native Ubuntu, the sloping-doorway notebook passed 695 tests, both organizer save layouts, and all four stock games. Each of the 596 controls and each of the 596 camera pictures matched the released notebook. The packaged source also reproduced all 2,991 river decisions and 2,093 minefield decisions across seven boards. [Restored measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/compatibility.json) · [Native organizer](https://github.com/lucronn/sdcp/actions/runs/51201236953)

## Checking the partly visible doorway in the May maze

The two opening JPEGs matched. The first differing control on their shared clock came at 0.8 seconds. The released player timed out after ten minutes. Its map counted 538 forward intervals and 11 distinct positions. The organizer recorded 1 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-may-ubuntu-51197675747.tar.zst) The revised player timed out after ten minutes. Its map counted 484 forward intervals and 17 distinct positions. The organizer recorded 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-may-ubuntu-51200871356.tar.zst) [Both full game clocks and controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-native-games.json)

## Two passages the May player actually crossed

The May player stepped right twice. On the first camera the near edge shifted **109 pixels**. On the second it shifted **108 pixels**. After each forward control, the far wall grew in all five measured columns. The player recorded 17 distinct positions on its map, up from 11. Both games timed out after ten minutes. [Camera measurements and video frames](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-two-doorways.json) · [Full attempts](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-native-games.json) [Watch the game cameras](sloping-doorway/may-two-doorways.mp4#t=0.1)

## Checking the partly visible doorway in the June maze

The two opening JPEGs matched. Every shared control matched. The released player finished in **4:00.350**, then sent 0 controls. Its map counted 131 forward intervals and 76 distinct positions. The organizer recorded 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-june-ubuntu-51200876551.tar.zst) [Watch the released player's finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/june-finish.mp4) The revised player finished in **4:00.350**, then sent 0 controls. Its map counted 131 forward intervals and 76 distinct positions. The organizer recorded 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-june-ubuntu-51200881098.tar.zst) [Watch the revised player's finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/june-finish.mp4) [Both full game clocks and controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/june-native-games.json) [Watch the game cameras](doorway-floor-crop/june-finish.mp4#t=0.1)

## Why the May player spent nine minutes retracing its steps

On the first May run the player's own map ran out of reachable directions to inspect at **55.2 seconds**. It made another 518 forward moves. The doorway trial closed a previously walked passage at 58.4 seconds. That left 12 uninspected directions outside its eight reachable positions. It made another 461 forward moves. The proposed change switches to the existing camera steering when this map is exhausted. Its first changed control on the recorded May pictures comes at **55.2 seconds**. The selected reader matched all 2,998 controls on those pictures. [Chronological reconstruction and both moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/two-may-maps.json) · [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/map_frontiers.py)

## The revised doorway reader on the three original mazes

December finished in **4:23.300**, with 0 controls after the result. Every shared control matched. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-december-ubuntu-51201232005.tar.zst) February finished in **3:59.850**, with 0 controls after the result. The first different shared control came at 176.8 seconds. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-february-ubuntu-51201232005.tar.zst) April finished in **1:49.750**, with 0 controls after the result. The first different shared control came at 48 seconds. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-april-ubuntu-51201232005.tar.zst) [First requests, complete control comparisons and game results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/three-native-games.json) · [Ubuntu clocks](https://github.com/lucronn/sdcp/actions/runs/51201232005) [Watch the game cameras](sloping-doorway/april-finish.mp4#t=0.1)

## Reviewing the doorway change across five native mazes

It added no photographed finish across the five full-game comparisons. The selected notebook has also changed its opening reader. This exact doorway build uses the earlier opening reader. December finished in **4:23.300**. February finished in **3:59.850**. April finished in **1:49.750**. May timed out. June finished in **4:00.350**. [Five outcomes and the selection decision](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/selection-review.json)

## Did the faster opening reader recover the missing May turn?

The original May player answered its first picture in 162.7 ms and next received frame 12. Frame 8 was missing. The fresh parent replied in 99.8 ms and next received frame 8. It timed out after ten minutes, with 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-may-ubuntu-51202157207.tar.zst) The faster opening reader replied in 73.3 ms and next received frame 8. It timed out after ten minutes, with 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-may-ubuntu-51202162287.tar.zst) [First requests, later controls and both complete game outcomes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/may-opening-clocks.json)

## The same May picture, two different moves

The two Ubuntu games received the same pictures and chose the same controls until **12.6 seconds**. The next move differed on the very same picture. The doorway player stepped sideways and the edge moved **109 pixels**. Its map reached 17 positions. The earlier reader recorded 11. The earlier reader timed out. The doorway reader timed out. [Full camera and control comparison](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-doorway-fresh-parent.json) [Watch the game cameras](sloping-doorway/may-doorway-same-opening.mp4#t=0.1)

## What happened after the May player ran out of routes

At **55 seconds** the trial ran out of reachable directions on its map and switched to camera steering. It issued 1,886 more controls including that decision. Replaying the release on the trial's pictures confirmed the first different move at **55 seconds**. The released player timed out at ten minutes. The trial timed out at ten minutes. The release next received frame 8, with 0 missing decision slots and 0 action errors over the whole game. The trial next received frame 8, with 0 missing decision slots and 0 action errors over the whole game. [Both full clocks, the handoff and camera hashes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/native-may.json) · [Original trial camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/exhausted-map-may-ubuntu-51203689867.tar.zst)

## How long the May players repeated the same views

The released player repeated the same playfield pixels, held controls and chosen moves every **21 seconds** from 390.4 seconds to the end. The camera recorded 9 complete cycles. The camera-steering trial repeated the same playfield pixels, held controls and chosen moves every **11.6 seconds** from 76.4 seconds to the end. The camera recorded 45 complete cycles. The comparison uses every supplied decision picture and omits the game's clock. [Periods and the original control sequences](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/repeated-camera.json) · [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/camera_cycle.py)

## A different turn after a repeated camera sequence

At **112.8 seconds** on the original May camera, the new player chose a short left look where the preceding player chose right. It requires three matching sequences of moving views and controls before changing a turn. The package passed 700 tests. On the selected notebook's three winning recordings the new player's controls matched December 2,999/2,999, February 2,999/2,999, April 2,999/2,999. [Original decision and all camera comparisons](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/earlier-cameras.json)

## Watching two identical May laps eleven seconds apart

The May player started repeating at **76.4 seconds**. The replay shows one complete lap beside the next. Every one of the **232** paired playfield pictures and its most recent control matches. The timer differs. The player completed 45 laps of the loop before time ran out. [Original frame numbers and measured area](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/may-repeated-lap.json) · [Full decision history](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/repeated-camera.json) [Watch the game cameras](exhausted-map/may-repeated-lap.mp4#t=0.1)

## The cost of checking whether a maze route has repeated

Before the map handoff, the same 274 decisions used **113.4 ms** of CPU in the parent and **110.3 ms** in the loop reader. The 95th percentile went from 1.838 to 1.776 ms. While steering from the camera, the same 289 decisions used **148.0 ms** of CPU in the parent and **148.2 ms** in the loop reader. The 95th percentile went from 0.765 to 0.752 ms. Five alternating pairs of fresh Mac processes replayed the original pictures from the Ubuntu game. The comparison ends before the first differing move at 112.8 seconds. [Every timing sample](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/matched-prefix-cpu.json) · [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/cycle_timing.py)

## The full May game after changing a repeated turn

The trial timed out at ten minutes. The earlier camera-steering player timed out at ten minutes. It first changed a turn at **112.8 seconds**. The normal replay reproduced all 2,999 moves and confirmed 8 alternate looks. Both live games received identical camera pictures and chose identical controls up to that decision. No period of 30 seconds or less matched the whole final minute. The parent had 38 different playfield crops in its last minute. The trial had 117. Its organizer recorded 0 missed slots and 0 action errors. [Compared clocks, original archives and photographed turns](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/native-may.json) [Watch the game cameras](repeated-corridor/may-first-alternate-look.mp4#t=0.1)

## Two first attempts on the unopened July maze

Both notebooks received the same first game picture. The earlier player finished in **3:28.550**. Its organizer recorded 0 missed slots and 0 action errors. It sent 0 further controls after the finish. The alternate-look trial finished in **3:28.550**. Its organizer recorded 0 missed slots and 0 action errors. It sent 0 further controls after the finish. The trial never triggered an alternate turn. 2,999 of 2,999 controls on the shared clock matched. [Both original games, scorecards and control histories](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/july-native.json) [Watch the exhausted-map finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/july-finish.mp4) [Watch the repeated-corridor finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/july-finish.mp4) [Watch the game cameras](repeated-corridor/july-finish.mp4#t=0.1)

## Checking for longer laps in both complete May games

The earlier player repeated an exact **11.6-second** sequence from 76.4 seconds through the end. The camera showed 45 complete laps, with 2,560 matching pairs of playfield pictures, held keys and choices. The alternate-look player had no exact sequence that lasted at least a minute and completed two laps through the end. Both games timed out. [Full clock measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/full-camera-cycles.json) · [Calculation](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/camera_cycle.py)

## Checking the alternate-look maze notebook against the stock games

On native Ubuntu, the alternate-look maze notebook passed 700 tests, both organizer save layouts, and all four stock games. Each of the 596 controls and each of the 596 camera pictures matched the released notebook. The packaged source also reproduced all 2,991 river decisions and 2,093 minefield decisions across seven boards. [Restored measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/compatibility.json) · [Native organizer](https://github.com/lucronn/sdcp/actions/runs/51207371752)

## Choosing a notebook after the May and July maze trials

The released notebook stays selected. The alternate-look player added no verified finish on the two transfer courses. It reproduced all 8,997 controls on the three previously won recordings and passed 700 installed tests. [Game outcomes and selected notebook](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/selection-review.json)

## The released player on the July transfer course

The released notebook finished July in **3:28.550**. The alternate-look notebook finished July in **3:28.550**. 11,996 of 11,996 shared game pictures matched. 2,999 of 2,999 shared controls matched. [Both scorecards, original cameras and full control histories](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/selected-july-clock.json) [Watch the game cameras](opening-bounds/july-finish.mp4#t=0.1)

## The released maze notebook on four full public contest games

On ARM64, **1 of 4** games qualified. The organizer applied **9,451 of 9,451** decisions it reached. 0 fell within play and went unfilled. Another 2,545 scheduled turns fell after the games stopped. On x86-64, **1 of 4** games qualified. The organizer applied **8,896 of 8,896** decisions it reached. 0 fell within play and went unfilled. Another 3,100 scheduled turns fell after the games stopped. The organizer supplied no raw scores and wrote 0.0 in all eight output rows. Both save layouts passed on each host and each participant served the four games without a callback error. [All eight game results and original archives](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/stock-clock/README.md) · [Native hosts](https://github.com/lucronn/sdcp/actions/runs/51205027608)
