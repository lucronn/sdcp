# Steering when a lane is visibly closing

The trial uses the normal 200-pixel-wide game picture. It measures how close a compact red or blue mark is to the green ship in the direction of its requested movement. It compares the same 90-degree sector in the preceding picture. If the distance falls by at least 6 pixels to 28 pixels or less, the trial checks the opposite route. Reversing requires at least 8 more pixels of visible space that way and room to travel inside the arena. The rule waits two decisions before another reversal. Missing pictures, menus and missing ship positions reset its history.

On 2,999 earlier stock decisions it changed 93 movements. Twelve fell one or two decisions before a confirmed loss. On 599 decisions from the previous second course it changed 17 movements, four immediately preceding a confirmed loss. All original point choices and waypoint updates matched on the same pictures. These two courses informed the thresholds.

The next test uses two previously unplayed organizer practice salts, `closing-clearance-c` and `closing-clearance-d`. Run the released notebook and the frozen trial for two minutes each on each course. Run released first on C, trial first on D. Ordinary competition entry points supply all controls in all four games. Keep the first attempts and their original cameras.

| Notebook | Notebook SHA-256 | Agent source SHA-256 |
| --- | --- | --- |
| Released | `2389ee08f07f9d84549137f51f73330a9da6f8f1ed0c0dbb3dcee163dd6f8d90` | `7cd75b6a569cc86c5e441d01e52479ca3be5d77b75cce86def420634af1549b6` |
| Clearance | `b09d4da3584f60bd3b1d02fd390a45a95fe5593882d8b4391d84b088d56a9272` | `a0857ef3ca1517ce211eadc9d402d55f14b467086f5554259a542450627f4e16` |

To advance, require all 599 decisions in each of the four games, a verified different movement on each course with matching camera and preceding control history, at least 3% more combined pictured cash, no earlier first ship loss on either course and no additional restarts per course. Confirm a ship loss with two pictures on either side of the counter change. Report cash, best individual game, ending ships and restarts separately. A course with unresolved first-loss evidence cannot pass the survival test. Qualification on a longer game follows only if all the criteria pass.

[Previous single-turn timing experiment](https://github.com/lucronn/sdcp/issues/148)
