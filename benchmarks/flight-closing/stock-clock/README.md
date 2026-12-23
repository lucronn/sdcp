# Reading the balances in a full stock flight

Asteroid Capitalist resets the cash counter when a new game starts. The practice runner now keeps the opening, the two pictures confirming the highest balance, and the printed end card when it appears. The complete recording lets you check the intervening decisions and restarts. [Registered comparison](registration.md)

## Stock flight results

The released notebook played **600 seconds** of Asteroid Capitalist on the default stock course. The best single game showed **$3,150**. Across 5 games the recorded total was **$10,550**. The organizer's practice row contained 0.0 and its raw score was unavailable. The practice runner kept **28 original pictures** (1,244,950 bytes) to support the per-game balances. The full camera check covered 3,000 pictures (130,591,826 bytes). On Ubuntu, 299 of 299 shared controls and 299 decision pictures matched. The revised runner saved 4 original pictures over its 60-second flight. Both runners rebuilt the same contestant notebook. The revised suite passed 697 tests. [Game balances and pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/full-game.json) · [Earlier stock circuit](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/earlier-circuit.json) · [Original downloads and updated practice runner](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures)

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
```

The normal `practice_notebook.py` command writes `flight_balance_pictures` into the game receipt. Each entry names an original frame, its game time and its SHA-256. The matching JPEG is in `flight-balances/`. Repeated references to the same JPEG share one file.

## The pictures behind each stock flight balance

The released notebook played **600 seconds** of Asteroid Capitalist on the default stock course. The best single game showed **$3,150**. Across 5 games the recorded total was **$10,550**. The organizer's practice row contained 0.0 and its raw score was unavailable. The practice runner kept **28 original pictures** (1,244,950 bytes) to support the per-game balances. The full camera check covered 3,000 pictures (130,591,826 bytes). On Ubuntu, 299 of 299 shared controls and 299 decision pictures matched. The revised runner saved 4 original pictures over its 60-second flight. Both runners rebuilt the same contestant notebook. The revised suite passed 697 tests. [Game balances and pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/full-game.json) · [Earlier stock circuit](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/earlier-circuit.json) · [Original downloads and updated practice runner](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures) [Watch the game cameras](stock-flight.mp4#t=0.1)
