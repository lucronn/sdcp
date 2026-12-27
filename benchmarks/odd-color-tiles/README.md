# Finding the differently shaded tile

In the same 30 seconds on the wide Faint board, the selected ring notebook stayed at the opening menu. The trial chose 24 tiles and the game showed **round 25 with all three lives**. The player finds a regular group of pieces and samples their interior colors. It clicks only after two pictures agree about which piece is different.

An independent pixel check located the odd tile at all 24 delivered tile clicks. It found the next stable board after 23 of them. The last visible round label advanced from 24 to 25 before the clock ended. Both notebooks received all 149 decisions, and the organizer reported zero refused or dropped inputs. [Round counter at every click](development-rounds.png) · [Selected notebook](selected-wide.json) · [Each trial click and its original image hashes](development-wide.json)

On the fresh 494 × 760 board the trial again made 24 correct choices in 30 seconds. On Color Hunter, an independently built game with four circles, it made 28 correct choices and reached level 29 with all three lives. The earlier notebook skipped every turn in both games. Each circle click was inside the unique-colored circle, followed by a new board, a changed printed level and the same three hearts. [All six runs and their confirmed clicks](mac-results.json) · [Original final frames](mac-final.png) · [Watch the comparison](../../media/practice-demos/odd-color-tiles/reading-the-grid.mp4)

The trial stopped clicking at 16.6 seconds in Color Hunter. On its last board three interiors measured RGB (124, 54, 65) and the fourth measured (121, 53, 64). The player requires a difference of at least four in one channel. The game supplied the identical JPEG for the last 65 decisions. [Five interior samples per circle](mac-last-circle.json)

The rebuilt player passed 1,005 installed-source tests. Kaggle ran version 1 privately with internet off. Its returned notebook reproduced all 447 decisions on the three recorded Mac games. [Hosted notebook and output](kaggle/hosted.json) · [Wide](kaggle/wide-replay.json) · [Narrow](kaggle/narrow-replay.json) · [Circles](kaggle/circles-replay.json)

## Ubuntu and release decision

Ubuntu also reached level 29 with all three hearts in Color Hunter. On both Faint boards the same notebook skipped all 149 turns at the opening menu. The Mac and Ubuntu notebooks were byte-identical. The ring notebook remains the selected contest download. The color notebook and the original game records are available as a prerelease. [Six Ubuntu final screens](ubuntu-final.png) · [Ubuntu clicks](ubuntu-results.json) · [Exact hosted artifact](ubuntu-receipt.json) · [Practice prerelease and source](https://github.com/lucronn/sdcp/releases/tag/different-colored-piece) · [Follow-up on reading the Play button](https://github.com/lucronn/sdcp/issues/301)

The two notebooks chose identical controls on all **595 requests actually delivered** in the four-game starter circuit. The organizer skipped the 18.8-second decision on Blarglike. A supplemental run at the same seed covered every one of its 149 decision times, including 18.8 seconds, and the two notebooks again matched throughout. The first run and its missed tick are preserved. [First circuit and supplemental run](public-starters.json) · [Qualification decision](qualification.json)

## Reproduce

Run `python build.py PARENT_SOURCE.tar.gz ORGANIZER_KIT EMPTY_BUILD_DIR` using the [compact parent source](https://github.com/lucronn/sdcp/releases/tag/compact-policy-sources). Extract either released six-game archive to an empty folder and run `python evidence.py FOLDER` to check the original JPEGs, inputs and organizer output. Extract the public-starter archive and run `python starters.py FOLDER/first` and `python starters.py FOLDER/blarglike blarglike`. The [file sizes and hashes](archives.json), [first frozen build](package.json) and [registered game conditions](protocol.md) identify the inputs.
