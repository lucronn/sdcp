# Reading the balances in a full stock flight

Asteroid Capitalist resets the cash counter when a new game starts. The practice runner now keeps the opening, the two pictures confirming the highest balance, and the printed end card when it appears. The complete recording lets you check the intervening decisions and restarts. [Registered comparison](registration.md)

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
