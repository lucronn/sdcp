# One title-screen click took 7.51 seconds

Six Linux four-game circuits received the identical first Asteroid Capitalist JPEG. Each notebook clicked Play at (796, 628). Five replies took between 8.4 and 66.3 ms. The score-strip notebook's reply took 7,511.9 ms. The game ran the click on frame 8, the gateway counted its receipt at frame 155, and the next picture offered for a decision was frame 156. This single exchange accounts for all 37 missed turns in that game.

![Six measured Linux replies beside the actual title screen](opening-times.png)

Of those 37 missing decision slots, the organizer evidence attributed one to a frame that had already rendered and 36 to the wall-clock rule. The circuit recorded the whole round trip. Its internal intervals were unmeasured. On Mac the title JPEG had a different hash. The two saved Mac circuits clicked the same button in 3.5 and 7.4 ms. [Eight archived openings and their input receipts](historical.json) · [Original Linux game picture](linux-opening.jpg)

I registered two fresh Linux repeats with the score-strip notebook. The first runs Asteroid Capitalist alone. The second runs it fourth, after racing, maze and Cavebots. Each repeat compares the first JPEG, complete click, time to return and next delivered decision with the original. The profiler records request preparation, time until the player starts, player time, and time to return its reply. [Registered comparison](https://github.com/lucronn/sdcp/issues/22#issuecomment-7862155314) · [Frozen notebook identities](../maze-startup-strip/identity.json)

Run `python history.py` to check the original comparisons, or `python figure.py` with Pillow and Matplotlib to redraw them. For a fresh organizer run use `python play.py PROJECT OFFICIAL NOTEBOOK OUTPUT alone` or replace `alone` with `fourth`. Run `python pack.py OUTPUT run.tar.gz` to retain the journals and organizer output, and `python measure.py run.tar.gz alone` with Polars to rejoin the clocks.

In the standalone repeat the same JPEG and click came back in 16.681 ms. The request took 1.446 ms to prepare, 4.714 ms to reach the callback, 9.765 ms inside the player and 0.756 ms to return. The game delivered all 149 decisions. [Rejoined clocks and opening receipt](alone.json) · [Original journals and organizer output](alone.tar.gz)

With Asteroid Capitalist fourth, the same first picture and click came back in 19.035 ms. Preparation took 2.292 ms, reaching the player took 6.079 ms, the player took 8.182 ms and the return took 2.482 ms. Both repeats received the next decision on frame 8. The four-game run delivered all 596 decisions. The 7.512-second delay did not recur in either measured repeat, so its original cause remains open. [Four-game clock comparison](fourth.json) · [Original journals and Parquet](fourth.tar.gz)
