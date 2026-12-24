# The target under the player

In Sokoban a character can cover a target completely. The old warehouse player opened a game with four crates, counted three targets and waited all 30 seconds. The revision stepped onto an empty square. When the next camera picture showed a target under the character’s former position and all four crates in place, it began solving. The first win appeared at **6.4 seconds**. [Watch the two cameras](../../../media/practice-demos/covered-warehouse-target/under-the-player.mp4) · [Check the original inputs and pictures](mac.json)

| Mac practice layout | Earlier notebook | With the observation step |
| --- | --- | --- |
| 13, development | 0 moves | Won in 6.4 s |
| 15, held out | 0 moves | Won in 8.0 s |
| 19, held out | 0 moves | Won in 6.2 s |
| 13, target removed | — | One walk. No push. |

Each paired run started with the same photograph and the same organizer seed. The earlier notebook on layout 13 was the immediate warehouse development build. On 15 and 19 it was the publicly selected contest notebook. All six runs received 149 decisions and 596 consecutive pictures. The complete photo audit checks the arrow acknowledgment, the vacated square, every crate movement, the final push and the next win picture. In the missing-target control the agent walked once, saw plain floor and waited for the remaining turns. [Registered tests](registration.md) · [Independent photo audit](measure.py) · [GitHub issue](https://github.com/lucronn/sdcp/issues/218)

## Where the starting position came from

I staged a position the original game could reach by walking onto a target without moving any crate. On layout 13 a separate participant pressed Right on the normal board. At frame 8 its entire JPEG matched the staged starting picture byte for byte. The same original game code handled rendering, walking, pushes and winning. The second reserved layout was 19 because 16, 17 and 18 had no target accessible without a push. This experiment tests a player that first sees a game already in progress. [Fixture and walk](fixture.py) · [Frame receipts](mac.json)

The new player uses a single reversible step only when exactly one target is missing. It prefers unmarked floor and checks the organizer acknowledgment and the complete visible arrangement before accepting the reveal. On an ordinary eight-episode camera it reproduced all 1,192 original decisions. Its installed suite passed 853 tests. [Player source change](player.patch) · [Rebuilt notebook identity](package.json) · [Eight-game replay](roster.json)
