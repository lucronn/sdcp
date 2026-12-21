# Remembering a card after it turns over

The contest gives one agent a short brief and screen pictures for each of 32 games. Four games are public. I used two independently written browser games to test a skill that is easy to miss in a screenshot: remembering what occupied a square after it becomes blank again. [Competition evaluation](https://www.kaggle.com/competitions/generalist-gaming-agent/overview/evaluation) · [Registered comparison](https://github.com/lucronn/sdcp/issues/71)

## A pineapple disappears

At **3.40 seconds** the player turned over the pineapple in the top row. The next card was an apple, and both cards went face down. At **16.40 seconds** it found another pineapple in the bottom row. At **17.40 seconds** it clicked the still-covered card in the top row. Both pineapples stayed visible. The notebook remembered the location and a small colour sample from the earlier picture. [Before the return click](fruit-trial/witness/348.jpg) · [Both pineapples visible](fruit-trial/witness/362.jpg) · [Six timestamped pictures and both click receipts](fruit-trial/witness.json)

The frozen notebook uncovered all twelve cards. The final picture had settled by **23.45 seconds**. The game displayed 100/100. The action record has **nine two-card attempts for six pairs**. The earlier notebook waited at the opening menu for the full minute. Both answered all 299 turns. [Trial's final picture](fruit-trial/finish.jpg) · [Earlier notebook's final picture](fruit-base/finish.jpg) · [Every click](fruit-trial/observations.json)

## Two cats, two different mouths

The follow-up tested whether the player could learn when the game rejected a guess. The repair finished all eight pairs on both the original board and a fresh shuffle. [Watch the two players and inspect the follow-up](rejections/)

I froze the notebook before it saw the second game. It matched the cucumbers and sunflowers. Then it picked two cats. They turned back over, which should have settled the matter. It chose those two squares together **26 times**, including its last request at 59.8 seconds. It finished with **two of eight pairs**. The installed notebook left the whole board face down. I kept the installed version. [Watch both games](remembering-a-card.mp4) · [Final emoji screen](emoji-trial/finish.jpg) · [Every requested click](emoji-trial/observations.json) · [The sunflower match](emoji-trial/witness.json)

| One minute per game | Installed notebook | Frozen trial |
| --- | ---: | ---: |
| Fruit Matcher, pairs visible at the finish | 0 of 6 | 6 of 6 |
| Memory Game, pairs visible at the finish | 0 of 8 | 2 of 8 |

All four runs answered 299 of 299 scheduled turns. Replaying the original pictures reproduced each player's controls. These pair counts come from the final screens of two independent practice games. [Scorecards and checks](results.json) · [Fresh-shuffle follow-up](https://github.com/lucronn/sdcp/issues/71#issuecomment-7903940678)

I also ran the frozen trial on the four public competition games. All **596** turns matched the installed version's recorded pictures and controls on the same starts. The trial still fell short of its requirement to finish both card games. [Four-game practice record](candidate-roster.json.gz) · [Organizer output](candidate-roster.parquet)

## What went into the test

The practice organizer supplied the same short brief for both games and drove their original animations. Each episode got 60 seconds at 960 × 800. The player received the ordinary competition frames, clock, control descriptions and input replies. It found the grid from repeated card backs, compared stable pictures of exposed faces and used the remembered location for a later click. Its source contains no fruit names, emoji list or board coordinates. [Reader](card_pairs.py) · [SDK and game file identities](fixtures.json)

I kept the first development run. It also completed Fruit Matcher. A separate drawn-board test exposed a one-sample alignment difference between matching symbols. The final version allows small shifts when matching faces, waits for a new reading after an observation gap and handles refused clicks. Its full contestant suite passed 421 tests. [Development run](fruit-development/observations.json) · [Five card-memory tests](test_card_pairs.py) · [Source test output](source-tests.log) · [Freeze posted before the transfer runs](https://github.com/lucronn/sdcp/issues/71#issuecomment-7903863797)

## Reproduce

The original games are [Fruit Matcher](https://github.com/mmenavas/memory-game/tree/7da33da0286588f5a4770a8f6ddab7ea20f28090) and [Memory Game](https://github.com/VeronicaCasanova/Memory_Game/tree/b96775e7cb545513d4290405769f811cb0a2e868). Check out those revisions into directories named `fruit` and `emoji` under one source directory. The public organizer ZIP and the original game files are checked before mounting. The notebook has no access to either game's source.

Download the [previously selected notebook](https://github.com/lucronn/sdcp/releases/download/animated-2048-full-board/sdcp-contest.ipynb) as `baseline.ipynb`. The reconstruction checks the resulting candidate byte for byte. Run the following from this directory with Python 3.11 or newer, NumPy, Pillow and Polars. The movie also requires FFmpeg.

```sh
python rebuild.py baseline.ipynb /tmp/card-candidate.ipynb
python prepare.py /path/to/generalist-gaming-agent.zip /path/to/checkouts /tmp/card-kit
python verify.py --check
python film.py /path/to/downloaded-game-archives /tmp/remembering-a-card.mp4
```

To replay the normal live test, use the [practice recorder](../unfamiliar-paddle/play.py) and the [recorder project](../animated-number-merge/README.md). Choose `board-1` or `board-2`, `--minutes 1`, `--day 2026-12-21` and the corresponding seed salt in [the registry](fixtures.json). The raw episodes preserve the original pictures, actions, organizer JSON and Parquet. [Download the notebooks and game archives](https://github.com/lucronn/sdcp/releases/tag/remembering-card-pairs)
