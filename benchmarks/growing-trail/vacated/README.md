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
