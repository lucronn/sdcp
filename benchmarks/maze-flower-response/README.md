# Which way did the flower move after this arrow?

I found 171 repeat visits in the selected notebook’s two ten-minute maze games where the board, approach and outgoing arrow matched. The nearby flower went to the same square **171 times**. When the board and approach matched but the outgoing arrow changed, the flower went to the same square **5 times out of 10**. Each comparison uses the latest qualifying earlier visit in that game. [Counts and examples by date](survey.json) · [Independent control and picture-ledger check](survey.py)

The trial learns from two earlier visits where it issued the proposed arrow. It compares the nearby walls and the direction the flower and player came from. At the first April fork, the ordinary down arrow could leave 18 charge at the stairs. Left could leave 20, the best of all four directions. The learned reserve was 42. The first prototype passed up the turn because it could never get to 42. The revised trial accepts the best affordable route when it also prepares a possible pickup. [Calculated costs and rejected cases](policy-mac.json) · [Matching Linux check](policy-linux.json)

I checked this smaller local comparison on arrows the selected player actually used. It got the flower’s next square right **52 times out of 59**. When it expected a flower beside the player, that happened **16 times out of 21**. Each forecast used only earlier visits in that game. [All 59 forecasts and observed cells](local-forecasts.json)

On a replay of the actual April inputs, the revised participant gave the same first **853 replies** as the recorded player. At decision 854 it issued left. This is evidence about the decision the trial makes. The flower’s response to that arrow needs a fresh practice. [Mac replay up to the first change](normal-mac.json) · [Linux replay](normal-linux.json)

The frozen notebook also completed a **12-second Linux organizer practice** with **59 of 59 decisions**, zero action errors and zero missing turns. This short run ended before the player had two prior visits to compare. Mac and Linux reproduced every issued action from its recorded visual readings. [Original organizer receipt](linux-organizer.json) · [Short-run replay](short-replay.json)

The full-game comparison includes April 17, September 16, and a July 23 board fixed before either July run. Each July notebook starts the game with empty memory. [Selection criteria and notebook identity](https://github.com/lucronn/sdcp/issues/33#issuecomment-7859969210) · [Rebuildable participant change](response.patch)

Run `python survey.py` with Pillow and Polars to check the same-board comparisons. With an extracted copy of the frozen participant and the organizer practice package, run `python local_forecasts.py runtime` and `python replay.py runtime linux-short` to check the local forecasts and all 59 Linux replies. [Short-practice inputs and controls](linux-short) · [Notebook identities](identity.json)
