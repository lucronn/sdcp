# Can the player recover in one turn after a row clears?

At 132.6 seconds in [an earlier practice game](../first-shift/e-trial.tar.xz), the bar had already dropped below the top. The previous row had vanished. SDCP waited 162 turns for the old pile to come back.

Compare the [selected player](../../maze-reserves/common-step/selection.json) with a [trial](package.json) built on the [five-tile reader](../../maze-reserves/terrain-window/README.md). The selected and parent notebooks have identical falling-block modules. The new code must verify the exact shifted pile and see the same piece in two positions within the supplied observation before resuming ordinary play. It can read one earlier picture.

Use the unmodified external practice board and the organizer's 20 Hz clock. Keep the first game for each player on each board. Alternate order, allow three minutes per player and keep every delivered picture. [Seed salts, order and hashes](protocol.json) · [Build and play](pair_games.py)

## Targets for development

- Reproduce all 899 selected replies on each of C, E, F and G. The first difference must be an Up press at frame 2652 on E. Require identical commands elsewhere on C, F and G.
- Repeat E live. Check the shared pictures and commands up to the decision, the selected player's 162 waits, the trial's rotation in the next pictures and an earlier next landing. Require at least one extra row on E.
- Count four previously unplayed boards H through K separately. Require identical opening pictures within a pair, distinct seeds across boards, at least as many verified rows in total on fresh boards, and no earlier game over on any board. Report all differences, including ties and per-board losses. A tie without a recovery tests compatibility.
- Check all replies and following receipts, no input errors or timeouts, the full clock, two independent row counts and evidence for each recovery. Rebuild the exact notebook and check the other games before development integration. A selection decision requires separate qualification.
