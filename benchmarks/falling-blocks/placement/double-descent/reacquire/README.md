# Recovering a falling piece after a missed landing

On the first fresh Mac game, both readers saw exactly the same board through frame 2080. The new reader requested a rotation there and the cyan bar turned at frame 2085. The previous reader kept the bar horizontal. The new version cleared **10 rows**, up from **6** for the double-tap prototype. The installed player also cleared **10**. [Watch the 14-second replay](recovery.mp4) · [Both original frames and the receipt](mac-recovery.json)

On the independent Linux board, the recovery cleared **7 rows** against **7** for the installed player and **4** for the confirmed-tap prototype. The recovery answered 899/899 calls on Mac and 898/899 on Linux. It tied the installed player on both boards and missed one Linux request. Both registries kept the installed notebook. [Original Linux recording](linux-candidate.tar.xz) · [All rows and controls](../reacquire.json) · [Decision](qualification.json)

![The earlier player waits while the updated player turns the cyan bar above the same fixed pile.](turn.png)

The previous notebook spent 108 decisions watching a cyan bar fall. It knew about 38 cells in the pile and saw eight extra. Four belonged to a yellow square that had already landed. The other four belonged to the next piece. The controller waited for a single four-cell piece and got its wish about 21 seconds later. [Original pictures and moves](../confirmed/mac-candidate.tar.xz)

The candidate compares two changed pictures. The lower four cells must stay in place and rest on the pile or floor. The upper four must form a separate piece that moved down one or two rows. Both groups must be connected and internally consistent in color. If those checks pass, the reader adds the stationary four to the pile and sends the moving four to its usual placement planner. [Controller change](recover-pile.patch)

Replaying the original 899 decisions put the first recovered input at frame 2080. The controller requested a rotation 0.2 seconds after the wait began. The tests also change the support, colors, direction of travel and visible cells to check when the reader should wait. [Reproducible replay](replay_stall.py) · [Frame and cell coordinates](stall.json) · [Registered before the games](https://github.com/lucronn/sdcp/issues/55)
