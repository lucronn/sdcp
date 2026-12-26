# Timing the next Dinosaur jump

On the original course, the selected notebook cleared **44 cactus groups in 52.80 seconds**. The trial cleared **70 in 85.35 seconds**. The visible score at the end of the first life rose from **508 to 868**. The independent digit reader could confirm 799 before losing the hundreds digit. The count of obstacles and time of impact come from the original pictures. [First-collision scoreboards](first-collision-huds.png) · [Paired replay](../../../media/practice-demos/runner-full-landing/next-jump.mp4)

At 52.40 seconds the two notebooks received the same picture. The runner was coming down. A jump requested on that turn would begin four frames later. The released player waited for the next picture because its preceding jump had been full-length. The trial queued the jump while airborne, using three frames of accelerating descent to check that the runner could land before the next key took effect. Both inputs were acknowledged. This was the last approach they shared before the released player hit the cactus. Their first different input in the complete race was earlier, at 10.40 seconds. [Replayed head positions and controls](approach.json) · [One-line player change](planner.patch)

## Independent courses

Both notebooks finished the first two unseen one-minute courses on Mac and Ubuntu. They each cleared 54 groups on course A and 51 on B. With two minutes on Ubuntu they eventually hit the same obstacles. On the third unseen course, the trial ran **42.25 seconds instead of 21.40**, clearing **36 groups instead of 16**. The entrant stayed frozen throughout. The independent courses showed different obstacles in the recorded game pictures. [Scored camera records](results.json) · [Course checks](courses.json) · [Registered course lengths and seeds](registration.md)

| Two-minute course | Released groups | Trial groups | Released first collision | Trial first collision |
| --- | ---: | ---: | ---: | ---: |
| Original, Mac and Ubuntu | 44 | 70 | 52.80 s | 85.35 s |
| A, Ubuntu | 61 | 61 | 66.35 s | 66.35 s |
| B, Ubuntu | 60 | 60 | 72.00 s | 72.00 s |
| C, Ubuntu | 16 | 36 | 21.40 s | 42.25 s |

## What was measured

This is local practice on the pinned upstream Dinosaur game using the public Kaggle organizer. The participant receives anonymous instructions, the Space key, original camera frames and ordinary input receipts. The scorer separately checks for a cactus in front, the airborne runner and the cactus passing behind. It recognizes a collision from the game-over lettering and restart icon. A still-moving runner at the cutoff supplies a lower bound on survival. The organizer supplies no leaderboard score for this game. [Game and organizer protocol](../protocol.json) · [Independent scorer](score.py)

The trial passed **945 installed source tests** on Mac and native Ubuntu. The development player passed 927 after integrating the same change. In live Mac practice the trial matched all **596 actions and pictures** across the four Kaggle starter openings from the previously downloaded notebook. Replaying **1,192 organizer requests** into separate release and trial notebook servers also produced identical actions across eight recorded episodes. [Build record](package.json) · [Live starter games](starters.json) · [Eight recorded episodes](roster.json) · [Original eight-episode cameras](../../mixed-practice-roster/complete-camera/)

Two receipts on the longer Ubuntu runs exposed a mistake in the first scoring script. The organizer counted a reply at frame 2254 with 2253 frames actually run. The first scorer required those numbers in the opposite order. Both replies took effect at frame 2256. The corrected check requires a successful acknowledgement for the preceding control and verifies both clocks against the effective frame. It recounts the first recordings. [Initial native runs](https://github.com/lucronn/sdcp/actions/runs/52003899006) · [Original endurance runs](https://github.com/lucronn/sdcp/actions/runs/52004434143) · [Native recount](https://github.com/lucronn/sdcp/actions/runs/52005280641)

## Reproduce a pair

The 18 Dinosaur runs delivered 8,382 replies and 33,528 camera frames. Every one of the 8,364 replies with a subsequent observation had a successful receipt. The slowest measured reply took 66.66 ms. Each two-minute repeat of A and B reproduced every control and camera from that player's first minute. [Scored runs](results.json) · [Matched prefixes](courses.json)

Download a host and course archive from the experimental release. Extract it into an empty directory, then pass that directory and the course name to the independent scorer. For the third Ubuntu course, use `python score.py recordings c-long` from this benchmark directory after extracting `ubuntu-c-long.tar` into `recordings`. The scorer reads both original pictures and the organizer's action and timing records. [Notebook, source and original cameras](https://github.com/lucronn/sdcp/releases/tag/runner-full-landing) · [Asset sizes and checksums](archives.json) · [Issue 287](https://github.com/lucronn/sdcp/issues/287)
