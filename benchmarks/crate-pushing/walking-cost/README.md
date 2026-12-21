# Walking between warehouse pushes

Each arrow costs the contestant one turn, whether it pushes a crate or just walks to the next one. The previous player found a legal sequence of pushes and took the shortest walk to each push in that order. I tested whether changing which crate it visits next could save a trip.

| Registered organizer game | Walking steps, original → trial | Pushes per player | Time to the win, original → trial |
| --- | ---: | ---: | ---: |
| Previously played warehouse | 36 → 32 | 18 | 11.2 s → 10.4 s |
| Fresh warehouse | 24 → 24 | 11 | 7.2 s → 7.2 s |

I followed each of the four crates from its starting square in the original pictures. Every crate took the same path in both versions on both boards. On the first board, the trial visited a different crate first. The new order saved the player four walking steps. The fresh board was a tie. [Pictured pushes in order](routes.json) · [Scorecards](results.json) · [Known board, original](../goal-check/board-1-trial/) and [trial](board-1-trial/) · [Fresh board, original](board-2-installed/) and [trial](board-2-trial/)

## Ten more warehouses

I froze the players and registered Boxoban test layouts 3 through 12. I gave each solver one opening picture per board, then independently checked every proposed walk and push against the source map. Both produced legal, complete routes on all ten. The trial planned fewer walking steps on seven and tied on three, cutting the total from **333 to 263**. Both needed **109 pushes**. These are route lengths calculated from the opening pictures. [Ten original openings](openings/) · [Every planned push](transfer.json) · [Registered protocol](https://github.com/lucronn/sdcp/issues/78#issuecomment-7906920424)

On map 6 the route check predicted the largest saving, so I picked it for a live demonstration. The earlier player walked **41** steps and won in **11.6 seconds**. The new player walked **17** and won in **6.8 seconds**. All 16 pushes in each run matched the predicted crate and direction in the original game pictures. Both parked all four crates. [Watch the side-by-side](walking-between-crates.mp4) · [Measured outcome](demonstration.json) · [Original game](board-6-installed/) and [trial](board-6-trial/) · [Follow-up registered before play](https://github.com/lucronn/sdcp/issues/78#issuecomment-7906944106)

## How the player chooses an order

The player first solves the board it can see. Each crate keeps that solution's sequence of pushes. The player then keeps up to 16 partial orders after each push. For each one, it counts the shortest walking distance to the spot behind the crate, checks that the spot is reachable, and checks that the destination is free. It uses an alternative only after finding a complete solution with fewer walking steps. It still sends a single arrow and checks the next picture. [Player](crate_puzzle.py) · [Regression tests](test_crate_puzzle.py)

## Public contest games

I also played the candidate on the four regular July 23 contest games for 30 seconds each. It matched all **596 decision pictures and controls** from the selected notebook's earlier circuit. The measured outcomes were 169 racing points, 20 maze points, 29 seconds of pictured Cavebots battle, and 540 flight-game dollars for both. [Per-game results](public-games.json) · [Organizer output and control traces](public-games/)

After selection on my Mac, the installed notebook won the fresh board again at **7.2 seconds**. All 1,196 pictures and all 299 controls matched its qualifying run. The active source rebuilt the frozen notebook exactly and passed 445 tests. [Installed run](selected-check/) · [Selection check](decision.json) · [Mac test output](mac-tests.txt) · [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/warehouse-walking-distance)

## Reproduce the comparison

Both players received the same anonymous game description, arrow controls and rendered pictures from the public practice gateway. Each game ran for one minute at 20 frames per second, with one decision every four frames. I reused the selected notebook's original game on map 1. Map 2 was kept unopened until the candidate source and notebook hashes were public. [Registration](registration.md) · [Dated freeze](https://github.com/lucronn/sdcp/issues/78#issuecomment-7906837784) · [Notebook identities](identity.json)

The game uses Tania Rascia's Sokoban with the previously tested board-independent goal check, and levels from the Boxoban test set. The fixture adapter and its seven render checks are unchanged. The transfer board changes only the starting map. [Game and board provenance](../goal-check/README.md) · [Complete transfer fixture](board-2-source.tar.gz) · [File digests](fixture-2.json)

The picture checker follows each single-cell move and verifies the arrow receipt, the last loose crate, its target and the game's original win message. A separate checker follows each individual crate from its own starting square. The walks column counts moves where all crates stay put. The pushes column includes the push that brings up the win message. [Picture and receipt checker](../score.py) · [Per-crate route checker](routes.py)

Use Python 3.12 or later with NumPy, Pillow and Polars, plus Node and FFmpeg. From this directory, run the following commands.

```sh
python -m unittest test_crate_puzzle
python results.py --check
python routes.py --check
python transfer.py --check
python demonstration.py --check
python decision.py --check
python film.py walking-between-crates.mp4
```

To rebuild the frozen candidate, download the [parent notebook](https://github.com/lucronn/sdcp/releases/download/warehouse-goals-player/sdcp-contest.ipynb) and run `python rebuild.py sdcp-contest.ipynb trial.ipynb`. The builder checks the parent, warehouse module and final notebook against their registered SHA-256 values.
