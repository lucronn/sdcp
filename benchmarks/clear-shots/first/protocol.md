I reproduced a lost shot in the practice notebook from #377. It picks the largest red target and checks for green after choosing. When green blocks its shot it skips the turn. A smaller red target can be wide open.

I changed the player to check the whole path of a forbidden object over the four frames before delivery and try the next clear shot. I also fixed the two historical pointer failures. It now checks for a named Start button and waits on a conditional instruction.

I froze these files before the fresh draw and the paired games.

- Parent notebook `cf374c8673efb28ef9b767a8abde6486497dc5e8d6a0ccd7e923e86bbf1de334`
- Trial notebook `73e00898f5a6c3c5a244c48bfa8750c58ee70991551ae32368497f5dbbea15ef`
- Browser plan, fixture, referee and camera reader pins in freeze.json `2b0f9819be9bc4e22433701a45a1872f59ff344f9bda00ad722437bd92073497`
- Generator trials.py `f4f2cf009e5169ba9890a6653dc2952009fc76b7b8767558c84b7d164bb9649c`

I’ll draw one new random seed and keep all 168 layouts. Each of 56 ordered color pairs appears at three screen sizes. The scorer will count hits at frame four, clicks that could cross the wrong color before delivery, and shots clear across the full interval. I require at least 160 clear hits, no forbidden or crossing clicks, no actions on 336 blocked, absent or busy controls, no late replies and p95 under 100 ms. Seed 393 was used in development.

Two 30-second courses each have 14 opportunities, ten with the larger target covered and four ordinary. One starts from a play icon and one from a printed Start button. Same seed, same course, alternating player order. I require matching pictures until the replies differ, clean receipts, zero input timeouts, at least 12 hits per course and a gain on the icon course. The icon pair measures the change after the menu. I’ll report the named menu separately.

I’ll check the original 144 targets and ten exclusions, at least 167 hits on the earlier 168 distractor cases, the board starts and both wording sets, 1,112 installed tests, the 596 starter moves and pictures, actual upload size and returned Kaggle notebook before selecting a practice build. The leaderboard requires a separate ranked run.
