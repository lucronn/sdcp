I have one ranked result, **0.164** for submission 60604440. The last practice build passed the starter checks. I want to see what those changes buy on games neither player has seen.

I fixed both notebooks before giving three independent authors one pair of games each. They got the mechanics, camera size, input clock and a common row of eight progress lights. They worked without access to the notebooks, implementation or previous fixtures. These are six original browser games in the organizer's local practice harness.

| Player | Notebook SHA-256 |
| --- | --- |
| [Ranked](https://github.com/lucronn/sdcp/blob/main/benchmarks/falling-blocks/bar-redraw/leaderboard.json) | `74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f` |
| [Practice #385](https://github.com/lucronn/sdcp/blob/main/benchmarks/number-instructions/selection.json) | `20ad02903e449c418e57c02b1fb8cd13f876a3cfe1499a44bbcd66a4f07d4f72` |

I’ll test each fixture with a separate legal opening that has to score at least once in six seconds. I’ll post the hashes of the games, successful controls and judging code before running the notebooks.

- Play each game for 30 seconds per notebook, one browser at a time. Alternate the first player. Keep the same seed, game files and instructions for both players.
- Check all 149 decisions, 596 picture samples and 148 subsequent receipts per game. Require matching pictures through the first different decision. Preserve any interrupted runs or missed deadlines and repeat the pair with the same settings if needed.
- Count points from the lamps in the recorded pictures. A higher count wins that game. Report every tie and every idle run. Compare how many different games each player scores in.
- Publish the raw camera records, scorer and side-by-side video. The sample covers one seed per game. Only Kaggle can score a ranked entry.
