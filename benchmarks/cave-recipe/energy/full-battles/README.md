# Ten minutes in Cavebots

The trial bought its smelter 28 seconds earlier and lost the battle at **9 minutes 2 seconds**. The installed contestant stayed in one visible battle for at least **9 minutes 59 seconds**. Both received all 2,999 scheduled turns on the same September 6 practice board. I kept the installed contestant. [Original defeat screen](pictures/e2e61507c7b02ec3e1ffe213278fee77273289c05803f52ca6197f9ab5886d23.jpg) · [All six main runs](results.json)

![Confirmed buildings and digs throughout the two ten-minute games](ten-minutes.png)

| Ten minutes on Mac | Installed | Early smelter |
| --- | ---: | ---: |
| First smelter paid | 61.8 s | 33.8 s |
| First generator paid | 203.0 s | 78.8 s |
| Paid buildings at five minutes | 4 | 2 |
| Confirmed digs across the episode | 38 | 27 |
| Paid buildings across the episode | 4 | 3 |

Both openings reproduced their previous one-minute games, picture for picture and action for action. At 32.6 seconds the players saw the same picture. The installed player clicked a bonus rock. The trial returned to a smelter it could now afford. Its third payment was in a fresh battle after the defeat. The defeated battle’s own card reported 16 bots and 44 excavated tiles. The table counts only digs confirmed by a changed tile and two later stone readings. The organizer supplied no numeric game score for either run. [Opening trial](../) · [Original score-card transcription](card-text.json)

## What happened on the VPS

| September 6 on Linux | Game seconds reached | Turns delivered of 299 | Confirmed digs | Paid buildings |
| --- | ---: | ---: | ---: | ---: |
| Installed, ordinary 300 s wall limit | 49.3 | 245 | 3 | 0 |
| Early smelter, ordinary limit | 48.2 | 237 | 1 | 1 generator |
| Installed, 480 s wall limit | 60.0 | 297 | 5 | 0 |
| Early smelter, 480 s wall limit | 60.0 | 298 | 4 | 0 |

All four openings had the same 13 recognized tile types. In the ordinary pair, the first different move came at 4.4 seconds on different pictures, before either player inspected a building site. None of the four runs triggered an early return to the smelter. All six main runs recorded zero rejected, dropped or errored actions. Missing scheduled observations are counted separately. [Turn-by-turn comparisons](results.json)

## Replaying the same opening on both hosts

Both notebooks also replayed exactly the same recorded requests on Mac and Linux. In each of the two VPS opening clips, both notebooks reproduced every live action on both operating systems (30 and 29 turns). On the 171-turn Mac recording, the early-smelter notebook reproduced all 171 on both hosts. The installed notebook reproduced the first 162, then chose the bonus rock at 32.6 seconds on both. Each replay stopped at its first different action. [All replies and fork positions](replay/results.json)

## A generator the short text reader missed

The same generator offer was visible to both players at 44.2 seconds. The smelter trial moved away. Adding the existing full-word reader made it press Q. The game charged one iron and six stone. It bought another generator ten seconds later. On the September opening, the full-word reader by itself also bought two generators and one smelter. [First offer](pictures/431284e6731bf3b97b063fa8e879017fc525ed47cc85c9f72141a27d9c37ebd8.jpg) · [First payment](pictures/ce8ce7de250db4be4c1ad3bc2c91680aafed0f60a65b3ec6edf2b374003f35b1.jpg)

| First minute on Mac | Confirmed digs | Paid buildings |
| --- | ---: | ---: |
| Installed | 3 | 0 |
| Early smelter | 3 | 1 |
| Full-word generator reader | 4 | 3 |
| Both changes | 3 | 3 |

Each received all 299 decisions. Both full-word players completed three verified purchases, though the original practice observer counted only one for each. The separate payment check reads the site heading, exact offer and balances in the original pictures, then verifies the accepted Q and the subsequent stone debit. Neither short trial reached a survival result. [All six offers and payments](offers.json) · [Full-word reader](../../generator.py)

## When a building offer covered the resource counter

At 118.6 seconds, a building offer drawn near the bottom of the board covered the word “Stone.” Its bright letter pixels fell from 414 to 21. The player skipped 25 turns. The offer disappeared and the counter became readable again at 123.6 seconds. The ten-minute trial had 36 interruptions at this same site, accounting for all 900 unrecognized pictures. This identifies the read failure. Its effect on survival is still unmeasured. [Before](pictures/ac3eaa21d507531bf2c340a72f43f06b176abe32bc9e2558fd9db0ac0a056f2a.jpg) · [Offer covering the counter](pictures/27bc640ca56f45565c7c397bb84686d50bdd5baf7420d140d38163eb4e2f1c8e.jpg) · [After](pictures/6088eee160f28ffc4aa636b71aa24aca5a0cdca31a8a8efd62c85d5bf7a64bd7.jpg)

The first 126-second capture missed two scheduled observations and took a different route at 22.6 seconds. A fresh capture matched every one of the full trial’s first 629 pictures and moves and supplied the original site images. [Both captures and the label counts](visibility.json)

## Reproduce the checks

Run these commands from this directory with Pillow, NumPy and Polars installed. The compressed journals retain the original decisions, receipts, picture digests, practice details and organizer summaries. The Parquet files are the organizer’s local submission rows.

```sh
python verify.py
python offers.py
python visibility.py
python check_replay.py
```

Download the three opening archives into one directory and pass it to `python check_replay.py --archives /path/to/openings` to check every original JPEG and input. To send the same pictures through a contestant yourself, run `python replay.py play /path/to/extracted/notebook /path/to/organizer/kit /path/to/openings/*.tar.xz`. Each trajectory stops on its first different reply. [Opening archives](https://github.com/lucronn/sdcp/releases/tag/cave-full-battle-openings) · [Notebook identities](../identity.json) · [Selection issue](https://github.com/lucronn/sdcp/issues/38)
