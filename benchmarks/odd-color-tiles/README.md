# Finding the differently shaded tile

In the same 30 seconds on the wide Faint board, the selected ring notebook stayed at the opening menu. The trial chose 24 tiles and the game showed **round 25 with all three lives**. The player finds a regular group of pieces and samples their interior colors. It clicks only after two pictures agree about which piece is different.

An independent pixel check located the odd tile at all 24 delivered tile clicks. It found the next stable board after 23 of them. The last visible round label advanced from 24 to 25 before the clock ended. Both notebooks received all 149 decisions, and the organizer reported zero refused or dropped inputs. [Round counter at every click](development-rounds.png) · [Selected notebook](selected-wide.json) · [Each trial click and its original image hashes](development-wide.json)

On the fresh 494 × 760 board the trial again made 24 correct choices in 30 seconds. On Color Hunter, an independently built game with four circles, it made 28 correct choices and reached level 29 with all three lives. The earlier notebook skipped every turn in both games. Each circle click was inside the unique-colored circle, followed by a new board, a changed printed level and the same three hearts. [All six runs and their confirmed clicks](mac-results.json) · [Original final frames](mac-final.png) · [Watch the comparison](../../media/practice-demos/odd-color-tiles/reading-the-grid.mp4)

The trial stopped clicking at 16.6 seconds in Color Hunter. On its last board three interiors measured RGB (124, 54, 65) and the fourth measured (121, 53, 64). The player requires a difference of at least four in one channel. The game supplied the identical JPEG for the last 65 decisions. [Five interior samples per circle](mac-last-circle.json)

The rebuilt player passed 1,005 installed-source tests. Kaggle ran version 1 privately with internet off. Its returned notebook reproduced all 447 decisions on the three recorded Mac games. [Hosted notebook and output](kaggle/hosted.json) · [Wide](kaggle/wide-replay.json) · [Narrow](kaggle/narrow-replay.json) · [Circles](kaggle/circles-replay.json)

The first frozen build is recorded in [package.json](package.json). The four public starter games and a second host are being checked. [Registered conditions](protocol.md) · [Live milestone](https://github.com/lucronn/sdcp/issues/300)
