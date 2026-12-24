# Can the maze player pick up one flower and still take the stairs?

## January result and contest selection

The candidate repeated **all 2,999 moves and decision pictures** on two Macs. Both times it held 9,225 on floor 75 and reached floor 76 for **9,348** on the final decision. The selected notebook held **9,102** in both games. Its first run missed five turns after seven minutes. The dedicated repeat missed the turns at 0.4, 0.8 and 1.0 seconds. Its first two replies took 206 and 415 ms against a 200 ms decision interval. Both players drew all 12,000 frames in each run. [Closing moves on three cameras](january-final.mp4#t=0.1) · [Scorecard](mac-january.json) · [Matching candidate turns and opening timings](january-repeats.json)

The January requirement needed all 2,999 replies from each player. I kept the existing contest download after the registered repeat. The candidate gained a floor in May and November and tied October and August. These are pictured practice scores. [Qualification checks](qualification.json) · [First January attempt](january-first-attempt/) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/racing-score-strip-shortcut)

The dedicated Mac saved both original games. Its reporting step expected an optional date field absent from those receipts. The recovery checked the photographed date, original seed and settled maze walls. The Mac read all 2,379 distinct pictures while keeping 22.5 MB of full pictures on temporary disk. A fresh Ubuntu runner downloaded the public archive, rebuilt both notebooks and reproduced the complete Mac scorecard from a full extraction. [Original recording](january-archive.json) · [Recovery receipt](january-verification.json) · [Native verification](https://github.com/lucronn/sdcp/actions/runs/51485638320) · [Original workflow failure](https://github.com/lucronn/sdcp/actions/runs/51480276992/job/159090895849)

The current notebook on the complete October board picked up a flower and still climbed at 117 seconds. The stair-first experiment walked past it. The new player checks the pictured walking distance through one flower and on to the exit. It keeps its original step if that step shortens the flower approach without crossing the stairs early. It reserves charge for the whole trip and clock time for two decisions per step, one extra step for flower contact and one decision to see the result. It reads the next picture afresh. [Implementation](planner.patch) · [Six boundary tests](test_flower_route.py)

The candidate was frozen before inspecting either fresh date’s scores. Its package passed 775 tests and built all six native helpers. Compare it with the original contest notebook on October, May and November. Preserve October’s score and the old January and August decisions, gain on at least one fresh date, and avoid a loss on the other before further release checks. [Public registration](https://github.com/lucronn/sdcp/issues/181#issuecomment-8014848570) · [Notebook identity](builds.json) · [Rebuilt package](package.json)

On the recorded October control the new player repeated all 599 moves. It followed the January winner for 2,980 of 2,999 moves before turning up at 596.2 seconds. On May it differed from the stair-first player's camera at 115.8 seconds and the control at 117.0. The new moves require fresh games to measure the outcome. A separate ten-minute January pair tests the published downloads against the historical 123-point gain. [October controls](october-control.json) · [January winner's camera](january-winner.json) · [Both May cameras](may-cameras.json) · [January registration](https://github.com/lucronn/sdcp/issues/181#issuecomment-8015011333)

## Three live Mac games

The new player kept October's extra flower and reached one more floor than the current contestant on both new dates. Every game finished with all 599 decisions and 2,400 drawn frames. On October the new player matched all 599 of the current player's moves and pictures. On May it waited until 117.0 seconds to take a different route and reached floor 17 by 119.4. On November the first different move came at 115.4 seconds. [Watch the three players](three-maze-players.mp4#t=0.1) · [Mac scorecards](mac-results.json)

| Last visible practice score | Current contestant | Stairs first | Flower, then stairs |
| --- | ---: | ---: | ---: |
| October | 300 | 285 | **300** |
| May | 384 | 408 | **408** |
| November | 416 | 442 | **442** |

May's current contestant reached 384 on its final decision. Its highest score on two successive decisions was 360. The stair-first player's October score disappeared after it ran out of charge. All displayed flower-then-stairs scores were also confirmed on successive decisions. The practice gateway saved 0.0 for each entry. [October originals](mac-october.json) · [May originals](mac-may.json) · [November originals](mac-november.json)

Across the three games, 1,373 of the new player’s stored picture paths matched pictures already in the corresponding control archives. The 32 additional pictures and all three sets of original action and organizer receipts took **7.52 MB**. Restoring each recording from its control and its new files reproduced the complete score audit. [Three additional archives](mac-deltas.json) · [Control archives](../archives.json) · [Restoration and audit](compare_live.py)

On November the new player matched every one of the stair-first player's 599 moves and decision pictures. On May it followed a third route, reaching floor 17 at 119.4 seconds. [Comparison with the stair-first recordings](compared-to-stairs.json)

## Native Ubuntu results

The public downloads played all three pairs again on Ubuntu x86-64. All six games finished and returned the same final and confirmed scores as the Mac. Each player delivered 599 replies and drew 2,400 frames per board. The October players also matched on every decision and picture. [Ubuntu scorecards](ubuntu-results.json) · [Original camera archives](ubuntu-archives.json) · [Host and notebook receipts](ubuntu-hosts.json)

## August and the four stock games

On August's board the two notebooks scored **504–504**. They matched on every one of the 599 decisions and pictures and completed all 2,400 frames apiece. The earlier stair-first player had scored 494 on this board. [August scorecard](mac-august.json) · [Original recording](august-archive.json) · [Registered August check](august-schedule.json)

Both notebooks completed 30 seconds in each of the organizer's four stock games on Ubuntu. Each game delivered all 149 replies without a drop. Steering and decision pictures matched throughout the three games outside the maze. The candidate also produced a save from both supported input layouts, built six native helpers and passed 775 installed tests. [Compatibility results](stock-qualification.json) · [Original Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51477116888)

The ten-minute January pair tests the remaining release condition. GitHub's Mac job ended before a runner started. The replacement uses the local Apple M4, the same two frozen downloads and the same pictured opening, seed and clock requirements. [Registered local pair](https://github.com/lucronn/sdcp/issues/181#issuecomment-8015439817) · [Hosted scheduling failure](https://github.com/lucronn/sdcp/actions/runs/51476283510/job/159077631990)

The local control reached 600 game seconds with 9,102 pictured points but missed five decisions after a 983.515 ms reply. The candidate played all 2,999 moves and held 9,225 points, reaching 9,348 on its last decision. All 808 final control pictures and actions matched the historical control at a one-second offset. The registered repeat uses the same downloads and criteria on a dedicated Mac. [Both original scorecards and the replay](january-first-attempt/) · [Repeat registration](https://github.com/lucronn/sdcp/issues/181#issuecomment-8015679948) · [Repeat job](https://github.com/lucronn/sdcp/actions/runs/51480276992)

An isolated Mac practice entry installed the public candidate and rebuilt its notebook byte for byte from the 102 pinned organizer files and published source. In a private copy of the development workspace the four changed contestant files produced that notebook and passed all 777 workspace tests. [Public download receipt](candidate-install.json) · [Workspace build](workspace-preview.json)

## Storage for repeated practice games

Re-recording the two November players' cameras tested whether the second player's JPEGs could share files with the first. Of its 474 distinct pictures, 455 matched byte for byte. This cut the additional picture data from **214.6 MB to 8.9 MB**, a **95.9% reduction**. All 599 decision images and both final frames were retained. Reading their scores again reproduced the original result. [Measured file sizes](capture-storage.json) · [Reproduce the measurement](capture_storage.py)

To rebuild the comparison film, put the three `mac-first-*.tar.zst` controls and the three `mac-*-flower-delta.tar.zst` files in the same directory. With the practice Python dependencies, FFmpeg and Zstandard installed, run the following from this folder. The renderer checks each archive digest and reads the scoreboard from the original JPEG on every displayed turn.

```sh
python three_players.py "$CONTESTANT_SOURCE" "$CAMERA_ARCHIVES" three-maze-players.mp4
```
