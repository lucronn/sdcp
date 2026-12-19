# Following the square the tail just left

At 4:32 the snake could turn left toward 98 open squares or right toward 42 and its food. In the previous picture the tail occupied one of those 42 squares. The new player took the right turn. It reached the food 1.4 seconds later, and the next picture of growth confirmed the pickup at 1.6 seconds. The earlier player turned left and restarted without that food. The new snake also restarted, 9.4 seconds after the fork. [Watch the 24-second comparison](food-route.mp4) · [Verify each move and pickup](fork.json)

![The tail square before and after the move and both open regions](just-cleared.png)

Each notebook played for ten minutes on each board. Each pair below is the installed notebook followed by the trial. The tall board used a seed neither notebook had played for this study.

| Board | Food collected | Longest snake | Restarts |
| --- | ---: | ---: | ---: |
| Wide | 184 → 176 | 77 → 86 | 3 → 2 |
| Second seed | 190 → 180 | 85 → 107 | 4 → 1 |
| New tall seed | 173 → 164 | 109 → 126 | 2 → 1 |

The trial retained at least 90% of the food on each board, grew longer on all three and restarted less often on each. It answered every one of its 8,997 scheduled turns. The installed notebook missed one turn on the tall board. The food counts come from the delivered pictures, with growth and a new food position required to confirm each pickup. [Registered thresholds](https://github.com/lucronn/sdcp/issues/45) · [All six games by minute](games.json)

The change is confined to one notebook cell. It uses the opening only when two consecutive poses show one adjacent head move, one emptied square, and no change in length. The wide trial made the same 2,999 decisions as the earlier space-only experiment. On the second seed their first 1,360 pictures and moves matched. The organizer then accepted opposite keys on the same frame. [Implementation](respect-emptied-cell.patch) · [Eight original decisions](openings.json) · [Notebook identities](identity.json)

The organizer used its public gateway with an external Snake game and anonymous controls. These games have no hosted Kaggle score. Recompute the results with `python measure_games.py` and `python fork.py`. [Organizer and asset identity](source.json) · [Wide trial](trial-wide.tar.xz) · [Second trial](trial-fresh.tar.xz) · [Tall control](control-holdout.tar.xz) · [Tall trial](trial-holdout.tar.xz) · [Original wide control](../long-games/trial-wide.tar.xz) · [Original second control](../long-games/trial-fresh.tar.xz)

## Ordinary games and selection

The trial matched the installed notebook in all four Mac games. Both scored 169 in the race, scored 20 in the maze, bought two cave buildings over a 29.0-second battle interval, and earned 540 in flight. Each answered 596 of 596 turns. On Linux the trial matched 169 race points, 20 maze points, two cave buildings and 550 flight earnings. Its longest pictured battle on the first run was 19.4 seconds against the control's 29.0. The trial answered 591 of 596 turns and the control answered 590. [First circuits](ordinary.json)

The registered Linux repeat ran the trial first. Both bought two buildings again. The trial's longest observed battle was 29.0 seconds and the control's was 11.4. Mac and Linux each passed 350 project tests. The selection rule accepted the trial after the repeat. [Selection criteria and both first results](qualification.json) · [Trial repeat](repeats/trial-cavebots.tar.xz) · [Control repeat](repeats/control-cavebots.tar.xz)

The active notebooks on Mac and Linux now end in a9ffae2. Both rebuilt to the same bytes and each scored one point in a fresh six-second maze served through its installed link. Mac answered 29 of 29 scheduled turns and Linux answered 26 of 29. Their first movement keys arrived at frames 64 and 68 respectively. [Both registry receipts and fresh games](selection.json)

I also ran the installed Linux notebook through the organizer’s stock save and competition rerun paths with external networking disabled. Both supported data layouts executed 13 cells and wrote the required save file. In a 30-second race the stock gateway accepted 149 replies, with zero refused or dropped inputs and zero agent errors. It supplied no score reading. [Rehearsal result](stock-entry/result.json) · [Gateway record](stock-entry/gateway/gga_run_details.json) · [Original Parquet row](stock-entry/gateway/submission.parquet)
