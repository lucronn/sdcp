# The same Snake turn on different keys

The notebook already knew when to turn in Snake and could read custom movement keys in Sokoban. The Snake controller still assumed arrows or WASD. I connected the two so that the player can act on a sentence such as “tap the K key to go down” while the snake keeps moving. [Watch the 16-second comparison](https://lucronn.github.io/sdcp/#replay-b64485eacee79f6e) · [Participant change](steering.patch) · [Test registered before play](registration.md)

## What the camera showed

On the wide board the old notebook received a table assigning Down to J. It sent **32 movement sequences and collected no apples**. When the same keys were described in sentences and Down became K, the old notebook waited all 149 turns.

The revision pressed **J** in the first layout and **K** in the second. Both presses reached the game at **2.05 seconds**. The snake kept going right for one square at 2.20 seconds, then moved down at 2.40. It collected **eight pieces** in each run. All **596 camera frames** in each matched the ordinary-arrow game. A pickup required three things in the pictures. The head reached the old food, the food appeared elsewhere, and the snake grew. [Frame numbers and key receipts](mac.json) · [Replay frame receipt](film.json)

| Tall board on Ubuntu, 30 seconds | Public download on arrows | Public download on either letter layout | Revision on arrows | Revision on either letter layout |
| --- | ---: | ---: | ---: | ---: |
| First food sequence | 8 | 0 | 8 | 8 |
| Second food sequence | 9 | 0 | 9 | 9 |

All twelve Ubuntu games delivered all 149 decisions. On both seeds, each revised letter layout reproduced every logical turn, decision picture and captured frame of the ordinary-arrow run. The game code differed only at four keyboard input constants. [Ubuntu measurements](ubuntu.json) · [Original runs](https://github.com/lucronn/sdcp/actions/runs/51894849054) · [Second seed](https://github.com/lucronn/sdcp/actions/runs/51895249918) · [Game file identities](fixtures.json)

I initially set two practice dates and got the same food sequence. The organizer uses the game ID and seed salt, so I kept the repeated run and registered a different salt before another set of games. In the first sequence the next food appeared at column 5, row 0. In the second it appeared at column 0, row 16. The two viewports on the first seed test rendering and input behavior. [Protocol correction](second-seed.md)

## What the words control

On the first turn requiring a key, the revision read all 48 assignments of an unused four-letter set written in tables or sentences. It waited on all five invalid examples and kept the original WASD response. The first version still let generic movement run on three additional camera, menu or negation instructions. The follow-up keeps those episodes in the trail controller and waits. [Original prefix tests](heldout.json) · [Follow-up cases, recordings and corrected notebook](scope/)

This is a timed practice experiment using an external Snake game through the public organizer. The first revision passed 897 installed tests and reproduced all 596 recorded decisions on the four ordinary contest games. [Stock-game replay](stock.json) · [Rebuild and test the first revision](build.py) · [Experimental assets](https://github.com/lucronn/sdcp/releases/tag/documented-snake-turns)

## Reproduce the measurements

With the project's Python 3.12 practice environment, download this study’s release assets and run `python verify.py PATH_TO_ASSETS` from this directory. It checks the hashes and rescores the games from their recorded images, input receipts and native organizer files. To rebuild the notebook, run `python build.py SELECTED_SOURCE_TAR_GZ FULL_PUBLIC_SDK NEW_DIRECTORY`. The source archive is from the preceding public download. [Download hashes](archives.json) · [Preceding release](https://github.com/lucronn/sdcp/releases/tag/prepared-game-rules) · [Issue 246](https://github.com/lucronn/sdcp/issues/246)
