# Recognizing a finished smelter

After the miner presses Q, two things can change in the picture. The stone balance can fall, and the construction offer can become a building with its name and health. On one August purchase the displayed price was five stone and the balance fell by four. The tooltip showed the completed smelter. [The original disagreement](../generator-line/smelter-pictures.png)

I used one previously paid August smelter to calibrate a reader for the entire printed heading. It checks the letters, punctuation, spaces and health percentage at one position. An accepted transition requires a pictured affordable smelter offer, a delivered Q, the same pointer position and the new heading. [Frozen heading reader](heading.py) · [Protocol](protocol.md)

Across four archived ten-minute games there were **43 Q orders**, including eight smelter orders. The two November players produced the same three smelter photo sequences. That leaves five distinct smelter purchases. Four showed the new heading five camera frames after the order (0.25 seconds), including the calibration purchase. The next scheduled decision that could read it was eight frames after Q (0.40 seconds). On the fifth, the smelter was paid for and the tooltip disappeared. The reader withheld a completion. Across the other 35 orders, none of 488 inspected post-Q camera frames matched. [Five distinct picture sequences](smelter-headings.png) · [Every order, receipt frame and first match](archived-orders.json)

The four archived games supplied 2,999, 2,997, 2,999 and 2,999 turns respectively in the JSON file order. The incomplete game had all the before/after frames and receipts used in its reported smelter transition. Six altered controls or sequences and all sixteen single-glyph erasures were rejected. [Run the checks](check.py) · [Results](checks.json)

### A live November replay

In an independent 60-second organizer game, the selected notebook answered **299 decisions** with **298 successful prior receipts**. Q landed on frame 841. The first full-health smelter heading and the first five-stone drop both appeared on frame 845, at **42.25 seconds**. They were available to the ordinary decision loop on frame 848. Both generator orders stayed outside the smelter count. The ordinary practice row was 0.0. [Live scorecard](november-live.json) · [Original cameras around Q and the full action ledger](november-q-cameras.tar.zst)

### An independent replay of the disputed order

At **441.4 seconds** the August miner again ordered the five-stone smelter. The order was delivered on frame 8829. At 441.60 seconds the offer was still on screen. At 441.75 seconds the same hover showed the completed building and the stone counter read 54, down from 58. The run had all 2,249 scheduled replies and 2,248 preceding action receipts. The practice recorder kept the last two images in each four-frame packet, which bounds the transition to that 0.15-second interval. [Recorded pictures, resource balances and frame hashes](august-partial-window.json)

A second 450-second run retained all four original images from every decision around Q. The construction menu was still present at **441.60 seconds**. At **441.65 seconds** the same hover showed “Smelter [HP: 100%]” and the stone counter read **54**. These were the first changes after the delivered Q at 441.45 seconds. The next participant decision was at 441.80 seconds. All 2,249 decisions and 2,248 prior receipts checked out. The restored camera archive gave the same results. [Watch both purchases](https://lucronn.github.io/sdcp/#replay-1390c9381b0f1def) · [Measured transitions](august-live.json) · [Original frames used in the video](film.json)

### A fresh September course

The selected miner placed nine building orders on this ten-minute course. All five smelter offers changed to a full-health smelter at the photographed site. The other four became full-health generators. The reader matched those five smelters and none of the four generators. The compact archive has the original order and post-order decision photos. It records the starting hover and the intervening input receipts. [Read all nine pairs](september-selected.jpg) · [Decision frames and picture hashes](september-selected.json)

### Trying the reading in the notebook

In the 450-second August recording, the miner waited until **443.00 seconds** for its next click after the disputed Q. A trial notebook now checks the complete heading at the original hover and requires the delivered Q and every intervening skip. On the recorded decision at **441.80 seconds** the parent kept waiting and the trial marked the site built. On the ordinary November payment both made the same next move. Ten altered input or camera sequences left the construction unresolved. The comparison starts from a pending inspection at each pictured site. The registered live games exercise the full trajectory. [Two picture checks and ten controls](participant/checks.json) · [Trial code](participant/agent.patch) · [Live comparison criteria](participant/protocol.md)

### Reproduce

Use the selected notebook's installed source and native helpers, the organizer environment from the [generator-price study](../generator-line/), and the [four original full-game archives](https://github.com/lucronn/sdcp/releases/tag/mine-scouting-full-games). Extract each historical game into a directory named for its archive under the same root. Set `games` to that root and `source` to the installed selected source. Run from the public repository.

```sh
study=benchmarks/cavebots/completed-smelter
reference="$games/full-aug-trial/cave_build_spend-7896.jpg"
python "$study/check.py" "$source" "$games/full-aug-trial"
python "$study/replay.py" "$source" "$games" > /tmp/smelter-orders.json
cmp /tmp/smelter-orders.json "$study/archived-orders.json"
python benchmarks/cavebots/first-visible-offer/opening/receipts.py restore "$study/november-q-cameras.tar.zst" /tmp/smelter-live
python "$study/live.py" /tmp/smelter-live "$reference" "$source" --case november > /tmp/smelter-live.json
cmp /tmp/smelter-live.json "$study/november-live.json"
```

The August camera archive contains the full ledger and the original four-frame packets around Q. Its reconstructed scorecard matches the one above. [Download the August cameras](https://github.com/lucronn/sdcp/releases/download/full-generator-price/august-smelter-cameras.tar.zst)

```sh
python benchmarks/cavebots/first-visible-offer/opening/receipts.py restore "$august_archive" /tmp/smelter-august
python "$study/live.py" /tmp/smelter-august "$study/calibration.jpg" "$source" --case august > /tmp/smelter-august.json
cmp /tmp/smelter-august.json "$study/august-live.json"
python "$study/film.py" "$source" /tmp/smelter-live /tmp/smelter-august "$study/november-live.json" "$study/august-live.json" /tmp/smelter.mp4 > /tmp/smelter-film.json
cmp /tmp/smelter-film.json "$study/film.json"
```
