# What happened in the missing picture?

The [selected player](../cleared-entry/selection.json) sees four pictures every 0.2 seconds. On board I at 19.15 seconds a square was resting on the pile. At 19.20 it disappeared. The next picture already showed the square back on the board and three cells of a new piece. The player waited 1.6 seconds for the remaining cell. Across H, I, J and K there were 15 such waits.

The trial may check the penultimate picture after a confirmed Down tap, when the last picture shows just the old pile. It must see a connected piece exactly one row lower and supported by the floor or pile. Keep the cells that would remain after any completed rows disappear. Only the very next observation may confirm that pile. Require the usual idle controls, acknowledged wait, clear space and two or three adjacent same-color cells at the top before tapping Down once. Steering still needs the full shape.

## First attempts

Use the [frozen boards, order and module hashes](protocol.json), [trial package](package.json) and the organizer at 20 Hz. Both players get 180 game seconds per board. Retain every first game on Ubuntu. Evaluate I separately from six new boards L through Q. Verify the archived decisions first. Recount from each new game’s pictures and check every new tap. A replay on a historical camera can identify changed decisions. Only live play can establish their effect.

- Require the same seed within a pair, different seeds between boards, identical pictures through the first changed decision and all earlier commands identical.
- Check 899 replies, 898 observable receipts, all 3,600 rendered frames, 3,596 supplied pictures and no input errors or timeouts per game. Verify every row removed against the shifted cells. Report the organizer score field separately.
- On I require the first new tap at frame 388, a current-player reveal at 420 and a faster trial reveal. Measure to the first picture of all four matching cells, including pictures between decisions.
- On at least four of the six fresh boards require an earlier full view at the first changed decision. Count a tie or an unfinished observation as zero faster reveals. Require more verified rows in total on the fresh boards and no earlier game over on any board.
- Replay both installed notebooks on their own cameras and check the other games and a second block layout before adopting a change in development. The competition selection has a separate qualification.
