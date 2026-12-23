# Reading the balances in a full stock flight

Asteroid Capitalist resets the cash counter when a new game starts. The practice runner now keeps the opening, the two pictures confirming the highest balance, and the printed end card when it appears. The complete recording lets you check the intervening decisions and restarts. [Registered comparison](registration.md)

## The pictures behind each stock flight balance

The best single game earned **$3,150**, or 54.7% of the $5,760 practice reference. Five games in ten minutes earned $10,550 in total. The organizer wrote 0.0 in its practice output and left the raw score blank. [Watch the ending and the reset](stock-flight.mp4) · [Measured balances](full-game.json)

All 2,999 decisions matched the earlier stock flight in their pictures, controls and HUD readings. In the fifth game, the final two pictures show $540. The earlier ledger stopped at $530. [Comparison with the previous flight](earlier-circuit.json) · [Final two pictures](earlier-closing-pair.json)

The practice runner keeps 28 original JPEGs (1,244,950 bytes) to verify all five balances. The complete camera recording uses 3,000 (130,591,826 bytes). Both Ubuntu practice runners produced the same 299 decisions and pictures in one minute. The updated source passed 697 tests and rebuilt the released contestant notebook byte for byte. [Ubuntu results](linux-minute.json) · [Full recording and practice source](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures)

| Game | First picture | Last in-game picture | Confirmed balance |
| --- | ---: | ---: | ---: |
| 1 | 0.6 s | 169.8 s | $3,150 |
| 2 | 170.4 s | 306.6 s | $2,340 |
| 3 | 307.2 s | 446.4 s | $2,450 |
| 4 | 447 s | 565.4 s | $2,070 |
| 5 | 566 s | 599.8 s | $540 |

## Reproduce the result

Use Python 3.12 and the same practice dependencies as the hosted stock roster. Build the updated practice source from the original `faster-first-maze-picture` source download. With the unpacked updated source, the stock flight recording, and the publishing checkout, run the following commands from this directory. [Original source release](https://github.com/lucronn/sdcp/releases/tag/faster-first-maze-picture) · [Practice requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt)

```sh
python package.py original-practice-source.tar.gz practice-source.tar.gz
mkdir updated-source
tar -xzf practice-source.tar.gz -C updated-source
python replay.py updated-source first-stock-flight > measured.json
python prior_flight.py ../../submission-output/public-roster/mac-public.tar.xz first-stock-flight > compared.json
python film.py first-stock-flight measured.json stock-flight.mp4
python ship_returns.py updated-source first-stock-flight > ship-returns.json
```

The normal `practice_notebook.py` command writes `flight_balance_pictures` into the game receipt. Each entry names an original frame, its game time and its SHA-256. The matching JPEG is in `flight-balances/`. Repeated references to the same JPEG share one file.

## Where the flight player keeps steering after losing sight of its ship

In the ten-minute Asteroid Capitalist practice run, the ship counter fell by one on **30** occasions confirmed by two pictures on each side. All 30 times, the player’s detector found no ship in the first picture showing the lower count, and the organizer accepted movement keys on that turn. On 28 occasions the detector also missed the next picture. On Ubuntu, both drops in the one-minute recording showed the same behavior. At 57.8 seconds on the Mac the count fell from eight to seven. The player steered up and left. The next pair with a detected ship began at 61.6 seconds. A paired game can test whether waiting for a fresh position helps the score. [All 30 events](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/ship-returns.json) · [Two Ubuntu events](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/ubuntu-ship-returns.json) · [Replay the measurement](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/ship_returns.py)
