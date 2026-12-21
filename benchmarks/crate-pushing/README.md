# Pushing crates from the pictured board

The installed player parked at most three of seven crates in a minute. The challenger finished the original Sokoban board in **7.8 seconds**, with 26 walking steps and 12 pushes. Moving the same board into a smaller window produced the same finish. [Watch both players](https://lucronn.github.io/sdcp/#milestone-pushing-seven-crates-into-place) · [Download the side-by-side](pushing-crates.mp4)

| One minute per player | Installed player | Challenger |
| --- | --- | --- |
| Original board, 960 × 800 | 3 of 7 goals | Win at 7.80 s |
| Same board, 800 × 720 | 3 of 7 goals | Win at 7.80 s |
| Unseen Boxoban board, 1050 × 880 | 1 of 4 goals | 4 of 4 at 7.20 s, no win message |

On the unseen board the last Up arrow parked the fourth crate. All four stayed green through the final picture at 59.8 seconds. The original game shows its win message only when **six distinct rows** contain parked crates. Four crates can never meet that condition. I kept the original win criterion and the installed Mac notebook. The four-game compatibility run was conditional on a win message in all three comparisons. [Final picture](transfer-trial/finish.jpg) · [Upstream win condition](https://github.com/taniarascia/sokoban/blob/23ee71c46566506d85445130c78dfae2b6347792/Sokoban.js#L77-L85) · [Registered selection rule](selection-plan.md) · [Mac selection](selection.json)

The challenger reads walls, the player, crates and goals from the picture. It searches for pushes that leave space to walk behind the next crate, then checks the visible positions after each arrow. Both players answered all 299 turns in each game. Replaying the recorded observations reproduced all **1,794 controls**. [Score comparison](results.json) · Original board ([installed](baseline/), [challenger](trial/)) · Smaller window ([installed](smaller-installed/), [challenger](smaller-trial/)) · Boxoban ([installed](transfer-installed/), [challenger](transfer-trial/))

## Practice setup

The first two pairs used Tania Rascia’s original Sokoban.js at revision `23ee71c`. Both players had one minute in the unmodified game at 960 × 800, then 800 × 720. The public contest gateway delivered the game pictures at 20 Hz and requested a control every four frames. The written brief described pushing crates onto goals. The gateway withheld the game name. The notebook received no level arrays or source files. [Original game](https://github.com/taniarascia/sokoban/tree/23ee71c46566506d85445130c78dfae2b6347792) · [Fixture, hashes and instructions](fixture.json)

For a different layout I chose puzzle zero from the published Boxoban test split before opening the level file. I changed the start map and canvas dimensions for a 10 × 10 warehouse. The rendering and keyboard code came from the same original game. Both frozen players got one minute at 1050 × 880. This checks a new arrangement of crates, walls and goals with the same style of artwork. Credit for the levels goes to Guez and colleagues, *An investigation of Model-free planning: boxoban levels* (2018). [Boxoban source and citation](https://github.com/google-deepmind/boxoban-levels/tree/78011d8c86ad423bfb2e1005012393b4c3c24409) · [Map adapter](prepare_transfer.py) · [Source licenses](licenses/)

## What counted

The independent checker reads original full-size pictures, compares the box and player positions, and matches visible changes to accepted arrows in chronological order. A win needs one gold crate remaining, all the others green, a legal final push into a visible goal, and the game’s win lettering in two consecutive pictures. The board disappears on that push. The heading continues to say “Level 1.” The organizer reported 0.0 for these external games. [Picture checker](score.py) · [Reviewed win lettering](win-glyph.png)

Some pictures reached the player one turn later than the input they showed. In the original trial, the Up arrow at 7.00 seconds first moved a crate in the picture at 7.25. The next Up arrow moved it again at 7.40. The intervening frame distinguishes the two pushes. The installed player also moved lines of touching crates in this game. The trial planner uses single-crate pushes.

## Reproduce

Each game directory includes a complete, self-contained `game.tar.gz`, the scorecard, the normal contestant replay result, the first and last delivered pictures and the archive digest. Run `python verify.py --check` with Python 3.12, NumPy and Pillow to check every original frame and receipt across the six games. [Registered criteria and outcomes](https://github.com/lucronn/sdcp/issues/75)

To rebuild the trial notebook, extract the [practice source archive](https://github.com/lucronn/sdcp/releases/tag/cave-dig-history). Apply `agent.patch` and `builder.patch` with `patch -p0` in that directory, copy `crate_puzzle.py` beside the builder and run `python build_submission.py trial.ipynb`. The notebook must match the trial digest in [identity.json](identity.json). The initial source test caught a case-sensitive rule matcher before it entered the game. The corrected contestant passed 443 tests. [Trial source](crate_puzzle.py) · [Tests](test_crate_puzzle.py) · [Test results](verified-tests.txt)

For a fresh original game, use the upstream files and the competition ZIP with [the shared fixture builder](../card-pairs/prepare.py), passing `--fixture fixture.json` or `--fixture smaller-fixture.json`. For Boxoban, run `python prepare_transfer.py ORGANIZER_ZIP ORIGINAL_GAME_DIR 000.txt EMPTY_SOURCE_DIR NEW_KIT_DIR`. Launch either notebook with the [organizer practice runner](../unfamiliar-paddle/play.py), game key `board-1`, `--minutes 1 --day 2026-12-21`. The participant and the evaluation process run separately.
