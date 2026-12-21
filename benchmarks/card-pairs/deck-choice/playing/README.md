# Getting the hand out of the way

Daniel’s memory game draws a hand big enough to hide several cards. My first player picked a deck in 0.8 seconds, then spent the minute staring at its own hand. Moving it aside uncovered ten cards in three staggered rows. When two matching buses fell through the next row, the next player lost track of the board. Waiting for the other card backs to reappear let it finish. [Watch the 15-second comparison](clearing-the-hand.mp4) · [Original game and artwork credits](../#original-game-and-artwork)

| Player | Pairs cleared | What the pictures showed |
| --- | --- | --- |
| Previously installed and first card-memory repair | 0/5 each | Both stayed on the six-deck chooser. [Earlier comparison](../results.json) |
| Opens a deck | 0/5 | A hand covered the board. [Final screen](opening-only/finish.jpg) |
| Moves the hand to the upper left | 0/5 | The arm still covered two rows. [Final screen](upper-left-margin/finish.jpg) |
| Moves to a clear margin | 1/5 | Two buses matched and fell across other cards. [Both faces](first-bus/witness/314.jpg) |
| Waits for that animation | 5/5 in 31.2 s | All five pairs left the pictured board. On the earlier emoji game this version shifted the first click by two pixels. [Matches](falling-buses/matches.json) · [Changed click](falling-buses-previous-cards.json) |
| Frozen player, known shuffle | 5/5 in 31.2 s | Fourteen card clicks and one deck selection. [Every pair](deck-known-final/matches.json) |
| Same frozen player, fresh shuffle | 5/5 in 38.2 s | Sixteen card clicks and one deck selection. [Every pair](deck-fresh-final/matches.json) |

The final player reproduced all 299 fruit controls and all 299 emoji controls from the previous notebook. Pooling the visible centers of a column restored the original emoji clicks. In four live public competition games, all 596 pictures and controls matched the installed notebook’s recordings. The source suite passed 436 tests. [Earlier game replays](previous-cards.json) · [Four-game results](results.json) · [Test output](source-tests.txt) · [Notebook frozen before the fresh run](https://github.com/lucronn/sdcp/issues/71#issuecomment-7904768816)

The same frozen notebook subsequently cleared an unseen shuffle in a smaller window and became the selected Mac notebook. [Independent comparison and installation](smaller-board/)

## How the pairs were counted

The grader checks the actual pictures delivered by the organizer. It requires acknowledged clicks at two distinct card locations. Both cards must have shown their backs before their clicks. The first face must still be pictured when the second card is selected. Two consecutive pictures must then show matching printed shapes and colors, followed by two pictures with both original squares empty. A card can keep falling after it leaves its square. Times in the table refer to the first empty picture in each confirmed pair. The game provides no numeric score. [Picture grader](pictured_matches.py) · [Clocks and complete control replays](results.json)

The release contains all six one-minute archives, the four development notebooks and the frozen player. The original game by Daniel and Bence A. Tóth uses card artwork by Delapouite and Lorc under CC BY 3.0. [Downloads](https://github.com/lucronn/sdcp/releases/tag/playing-past-the-hand) · [Original license and credits](https://github.com/bence-toth/daniel-memory-game/tree/374eda83f4c743aa7d18e57ad78b4271e7ebafab#license) · [Artwork license](https://creativecommons.org/licenses/by/3.0/)

## Reproduce the comparison

Download the previous notebook `card-memory-feedback.ipynb` and the two earlier fresh card archives from the [previous release](https://github.com/lucronn/sdcp/releases/tag/card-memory-fresh-shuffle). Download this study’s game archives to the same directory. Use the previous [fixture instructions](../#reproduce-the-practice) to prepare the organizer and original game. From this directory, run with Python 3.11+, Pillow, NumPy, Polars and FFmpeg.

```sh
python rebuild.py /path/to/card-memory-feedback.ipynb /tmp/deck-player.ipynb
python check.py --archives /path/to/archives --check
python ../../rejections/replay.py /path/to/archives /tmp/clearing-the-hand.mp4 --story story.json
```

The two earlier card replays use the original fruit and emoji kit and the worker directory created by running the frozen notebook. The [replay command](previous_cards.py) accepts the archives, that kit and that worker as its three arguments.
