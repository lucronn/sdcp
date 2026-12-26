# Timing the next Dinosaur jump

On the original course, the selected notebook cleared **44 cactus groups in 52.80 seconds**. The trial cleared **70 in 85.35 seconds**. The visible score at the end of the first life rose from **508 to 868**. The independent digit reader could confirm 799 before losing the hundreds digit. The count of obstacles and time of impact come from the original pictures. [First-collision scoreboards](first-collision-huds.png) · [Paired replay](../../../media/practice-demos/runner-full-landing/next-jump.mp4)

At 52.40 seconds the two notebooks received the same picture. The runner was coming down. A jump requested on that turn would begin four frames later. The released player waited for the next picture because its preceding jump had been full-length. The trial queued the jump while airborne, using three frames of accelerating descent to check that the runner could land before the next key took effect. Both inputs were acknowledged. This was the last approach they shared before the released player hit the cactus. Their first different input in the complete race was earlier, at 10.40 seconds. [Replayed head positions and controls](approach.json) · [One-line player change](planner.patch)

## Independent courses

Both notebooks finished the first two unseen one-minute courses on Ubuntu. They each cleared 54 groups on course A and 51 on B. Both were still running at the time limit. The same frozen notebooks entered a two-minute extension on both roads and a third unseen road. [Scored camera records](results.json) · [Registered courses and thresholds](registration.md) · [Native practice](https://github.com/lucronn/sdcp/actions/runs/52003899006) · [Extended practice](https://github.com/lucronn/sdcp/actions/runs/52004434143)

## What was measured

This is local practice on the pinned upstream Dinosaur game using the public Kaggle organizer. The participant receives anonymous instructions, the Space key, original camera frames and ordinary input receipts. The scorer separately checks for a cactus in front, the airborne runner and the cactus passing behind. It recognizes a collision from the game-over lettering and restart icon. A still-moving runner at the cutoff supplies a lower bound on survival. The organizer supplies no leaderboard score for this game. [Game and organizer protocol](../protocol.json) · [Independent scorer](score.py)

The trial passed **945 installed source tests**. Replaying the same **1,192 organizer requests** into separate release and trial notebook servers produced identical actions across eight other episodes, including all four starter games. This check compares actions on recorded pictures. [Build record](package.json) · [Per-game comparisons](roster.json) · [Original eight-episode cameras](../../mixed-practice-roster/complete-camera/) · [Issue 287](https://github.com/lucronn/sdcp/issues/287)
