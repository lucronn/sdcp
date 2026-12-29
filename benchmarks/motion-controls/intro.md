On the four new games in [#389](https://github.com/lucronn/sdcp/issues/389) SDCP cleared both puzzles. It missed every return in Neon Squash and skipped every turn in Ion Drift.

I’m working on how the player distinguishes a direction from a location and how it reads instructions that mix targeting, scoring and hazards. I also measured where aiming time goes. One filter took 72% of a 72-decision sample.

I’ll compare two frozen notebooks on the same inputs. I need a higher score in both missed games and at least two of four motion games written after the freeze, with no losses across the full set. Each game gets its own check that an opening move can score. I’ll register the new games and seeds before play, verify the clocks and replay every decision.

The separate aiming checks require 168 of 168 hits with one hazard, at least 990 of 1,008 with two, zero bad controls or forbidden hits, every reply below 200 ms and a two-hazard median under 22.5 ms and half the previous player’s median. I’ll verify the earlier tests, 447 puzzle decisions and four public practice starters.

These are local practice results. My official Kaggle score is 0.164.
