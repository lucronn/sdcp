# Does a late picture justify two taps?

On the [previous practice release](https://github.com/lucronn/sdcp/releases/tag/landing-frame), the decision picture often repeats just before a fall becomes visible. On L the piece is still at frame 52 after a single Down at 48. The four pictures from 53 through 56 show it one row lower. The player has already discarded the press.

## What the player can use

Keep the existing pose for one wait on the ordinary court. Require 20 Hz with four supplied pictures per decision, one clean idle-start Down, four identical pictures matching the previous decision, an accepted press with a scheduled release, then an acknowledged wait. Require four stable pictures of the same shape one row lower in the same column with the same pile, idle controls, a fresh Down plan and six rows of clear space below. Send a neutral frame then two separated Down taps as one sequence. Other paths use the ordinary rules. [Patch](delayed.patch) · [Tests](test_delayed_drop.py)

The two installed notebooks replayed all 6,293 old decisions from seven cameras. The earlier player reproduced every reply. The trial requested 462 pairs on those pictures. The independent reader verified the evidence before all 462 requests. On the original single taps 424 showed one step, 36 had other motion and two reached the clock limit. Later replies in an old recording still describe the first player. Only live games can establish the result. [Old cameras](history.json) · [Replay](replay_games.py)

## First attempts on Ubuntu

Compare the previous trial, labeled `selected` in the files, with the [new trial](package.json). The selected Kaggle notebook has its own qualification. Each notebook gets one 180-second game per board with the same [kit, seeds, order and module hashes](protocol.json). Repeat L and report it separately from R through W. Keep the first games even if a check fails.

- Require distinct seeds between boards, identical commands up to the first difference within each pair and identical pictures through that decision. For the movement check require identical pictures through four frames later. That last common picture precedes the new input.
- On L require the first change at frame 56. Starting from the pose at frame 60, require single-row advances at 62 and 64 for the trial and one at 61 for the previous player. At the first different decision on each new board, apply the same relative timing. Require at least four of six new boards to show both taps against one. Count an ambiguous or unfinished observation as zero. [Independent reader](measure_drop.py)
- Require all 3,600 frames rendered, 3,596 supplied, 899 replies, 898 observable receipts, zero input failures and zero timeouts per game. Reconstruct clears from the visible cells and the shifted pile. Report the organizer output separately.
- Adopt in development only with more total verified rows **and** more placed pieces on the six fresh boards, no earlier loss on any board, all checks above, exact own-camera replays and matching controls on the alternate court and other games. [Decision checks](results.py)
