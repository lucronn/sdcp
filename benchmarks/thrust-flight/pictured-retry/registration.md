# Can the plane play a second round?

In the released October flight the plane cleared five gates, crashed at 31.2 seconds, and spent the rest of the 45-second practice game on a screen that said “Press Space to retry.” There were 69 decisions after the first loss. None pressed Space. [Previous comparison and original flights](https://github.com/lucronn/sdcp/issues/117)

The trial reads a documented retry key and its purpose side by side using the existing screenshot word reader. It requires two matching pictures after observed aircraft motion. It asks once for that key and clears the old motion history.

Run the unchanged released notebook and the trial separately on October 17 with the same organizer, brief, and seed. Require all 224 replies, 896 camera frames, and 900 draws. The released flight must reproduce the archived October controls and pictures. The trial must match through the original crash, get its retry acknowledged within 1.2 game seconds of loss, fly at least eight seconds in a second round, and clear at least one new gate. Every retry needs a photographed loss. Report best single-flight gates separately from total gates across attempts.

If October passes, compare September 6, November 8, and the previously untested December 3 course (salt `pictured-flight-retry-dec03`). Require no premature retries, no reduction in best single-flight gates, and clean clocks on each. On a course where the release never loses, require identical controls and pictures. For selection, rebuild the package, pass the full test suite, repeat all 224 October controls and 896 pictures, and match the four stock games for 149 control decisions, decision pictures and pictured score per game. Retain the first attempt in every scheduled slot and keep the release if a required condition fails.

The released notebook is `28449759960ad97a50c23a46f0d421056be7ccefc70ae3dae3862c95a3ec98c3`. The frozen trial is `93a2885df9888ef5c60da24d8f11ed56f5a401780af7b9445a17bfcb67b03e46`. Its 539 source tests passed before the first game.
