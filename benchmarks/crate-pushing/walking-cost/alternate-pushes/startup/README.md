# Catching the second turn

The contest server launches the player before it starts the game clock. I moved the rule reader’s imports and pattern setup into that window. In six paired Ubuntu games on two warehouses, the old player missed three scheduled decisions. The revision answered **894 of 894**, won all six, and pressed exactly the same keys as its opponent on each board. [Watch one missed turn and the recovery](https://github.com/lucronn/sdcp/releases/download/prepared-game-rules/first-reply.mp4) · [Read the test registered before play](https://github.com/lucronn/sdcp/issues/244)

| Ubuntu, three fresh pairs per board | Median first reply, old → prepared | Median player CPU on first turn | Scheduled decisions, old → prepared |
| --- | ---: | ---: | ---: |
| Warehouse 79 | 113.2 → 15.4 ms | 96.9 → 7.9 ms | 446 → 447 of 447 |
| Warehouse 100 | 107.2 → 30.7 ms | 102.5 → 19.9 ms | 445 → 447 of 447 |

In the filmed pair both players pressed the same 30 arrows. The old player missed the second turn and won at **7.2 seconds**. The revision answered it and won at **7.0 seconds**. In a second pair the old player missed two turns and finished at 6.8 seconds. The revision finished at 6.4. The other four pairs tied on game time. All twelve target runs retained all 596 camera frames, including frames recovered from the organizer’s history after a missed turn. [Ubuntu scorecards and individual clocks](ubuntu.json) · [Original camera strips, physical keys, receipts and clocks](https://github.com/lucronn/sdcp/releases/download/prepared-game-rules/ubuntu-pairs.tar)

Earlier setup has a cost. Median constructor CPU on Ubuntu went from **7.6 to 91.8 ms**, measured separately in fresh processes before the first picture. On Mac it went from 3.1 to 44.1 ms. The player sees an empty set of instructions during preparation and starts the actual episode with a fresh reader. Request-to-reply time includes the organizer’s preparation and delivery. Player CPU counts work on the decision thread. [Player change](startup.patch) · [Constructor measurement](start_cost.py) · [892 installed tests](installed-tests.txt)

## Fresh boards and controls

Both players also won on warehouse 153 and with the arrow keys reversed. On Ubuntu 153, both used 31 arrows and finished at 6.4 seconds, but their fourth key differed. On that turn, the old player saw its preceding picture again after an accepted Down press. The new player's camera had already changed. The separate Mac pair played identical keys. Across all four Mac pairs, both players won, matched every arrow and answered every turn. [Mac scorecards](mac.json) · [Mac camera archives](https://github.com/lucronn/sdcp/releases/download/prepared-game-rules/mac-pairs.tar)

## Standard contest games

I ran Off-Line, Blarglike, Cavebots and Asteroid Capitalist for 30 seconds each. Across those four games all **596 inputs and 596 decision pictures** matched the preceding practice release on Ubuntu. The independent Mac run also matched all 596. The frozen notebook ran through both supported offline save layouts on Ubuntu, compiled its six helpers and produced the expected submission file in each. This timed comparison preceded the [public practice selection](qualification/). [Ubuntu circuit and saves](ubuntu-stock.json) · [Mac circuit](mac-stock.json) · [Download hashes](archives.json)

## Repeat the checks

### Does preparing early change later play?

I replayed the same 32 episodes in both orders, keeping one player alive through each order. The prepared and unprepared walking-cost planners gave identical answers on all **12,836 decisions**. Both differed from the preceding contest download on 36 warehouse decisions in each order. Every other decision matched the download. In a fresh play-through of that original warehouse, both saw its archived starting picture and seed. The earlier download won in **5.0 seconds with 24 arrows**. The prepared walking-cost player won in **4.8 seconds with 23 arrows**. Both answered all 149 turns. [Results](compatibility.json) · [Decision ledgers and both live cameras](https://github.com/lucronn/sdcp/releases/download/prepared-game-rules/startup-compatibility.tar.gz)

I also gave both notebooks each of the two complete Ubuntu recordings of warehouse 153. Both reproduced all **298 original actions** when they received the same pictures, controls and receipts. Run `python compare_histories.py startup-compatibility.tar.gz ubuntu-boundaries.tar.gz` with the second archive from the preceding release to verify the comparisons. [Replay check](compare_histories.py)

### Rebuild the live scorecards

Download the assets from the prepared release and both stock archives from the preceding release. Run `python verify.py ASSETS SELECTED_ASSETS` with the practice Python environment. It checks each download’s hash, scores the original camera frames, matches the organizer’s receipts, recalculates CPU and reply times, and compares the standard games and save records. Each host’s pairs archive contains a separate compressed recording for every configured pair. The film shows Ubuntu pair 79-2, the first pair in the registered order with a recovered turn. [Prepared release](https://github.com/lucronn/sdcp/releases/tag/prepared-game-rules) · [Preceding practice release](https://github.com/lucronn/sdcp/releases/tag/pictured-warehouse-movement) · [Native workflow](https://github.com/lucronn/sdcp/actions/runs/51890354320) · [Film receipt](film.json)

The Mac warehouse runs used the existing isolated practice kit. A rebuild from the full 102-file organizer distribution matched every game asset, runtime module, viewport and control definition they used. The three ordinary fixtures had different registry defaults for game length and an extra comment in the full distribution. The command explicitly set all eight local games to 30 seconds and the organizer recorded that duration for each. [Per-file check](mac-kit.json)
