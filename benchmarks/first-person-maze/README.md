# Navigating a first-person maze

Harrison Webster’s game gives the player a green exit, WASD movement and two keys for looking around. The camera sits inside the maze. The contest notebook has to decide when a change of view is worth spending a move on. [Original MIT-licensed game](https://github.com/h-webster/3dmaze/tree/728d1e130384368e918598f12696fcb4776f16de) · [Opening photograph](opening.jpg)

On the first one-minute December game, the five-bay release answered all 299 turns. It made 62 movement sequences and never used a look key. Across the 1,196 original pictures, the playable view never contained a contiguous green patch large enough for the referee. No finish was observed. The 9.583 seconds printed alongside the game is the developer’s record. [Camera measurements and controls](december-baseline.json)

The first trial reads how tall the walls look above the floor. It turns when the path ahead is blocked and checks for green across the new view. I froze its notebook before playing a second seed. Course A and B both run for 60 seconds with 1000 × 760 pictures. The first three additional source tests check control eligibility, wall and floor geometry and unreadable scenes. All 647 tests passed. [Source and tests](navigation.patch) · [First-attempt registration](https://github.com/lucronn/sdcp/issues/144)

Reproduce a course with `stage.py SDK CACHE KIT a` or `b`. Use the notebook recorder in `../unfamiliar-paddle/play.py`, the dates and salts in the registration, game `corridor` and `--minutes 1`. The staging script verifies the original game and p5 1.11.11 archives and makes the two library imports local so the organizer can run offline. Run `review.py GAME` to measure the original camera and controls. [Offline staging](stage.py) · [Camera referee](review.py)
