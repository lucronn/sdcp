# One notebook across eight episodes

Each notebook played four public games and four anonymous episodes without restarting. Across both notebooks on Mac and Ubuntu, all **32 episodes** delivered every scheduled reply and camera frame. The installed player waited at the Simon menus. The experimental player cleared **eight Hard rounds and six Easy rounds** in 30 seconds on each host. Both players won Connect Four and solved the four-crate Sokoban board. [Watch the two Mac players on the same clock](../../media/practice-demos/mixed-practice-roster/eight-episodes.mp4) · [Frozen protocol](registration.md) · [Notebook identities](releases.json)

The anonymous episodes used previously tested titles, with Simon appearing in two modes. The organizers' normal instructions and pictures were available. The title, genre and game ID were withheld. The target required both puzzle wins and at least three rounds per memory mode. A round counts only when the photographed flashes, applied clicks and next level heading agree. The four public games produced matching moves and visible readings between the notebooks on each host. Asteroid Capitalist ended at 520 dollars on Mac and 570 on Ubuntu. [Mac scores](mac.json) · [Ubuntu scores, package checks and offline saves](ubuntu.json) · [Ubuntu organizer job](https://github.com/lucronn/sdcp/actions/runs/51671717950)

| Episode, organizer order | Mac installed | Mac experimental | Ubuntu installed | Ubuntu experimental |
| --- | --- | --- | --- | --- |
| Simon Hard | 0 rounds | 8 rounds | 0 rounds | 8 rounds |
| Off Line | 168 points | 168 points | 168 points | 168 points |
| Simon Easy | 0 rounds | 6 rounds | 0 rounds | 6 rounds |
| Blarglike | 54 points | 54 points | 54 points | 54 points |
| Connect Four | Won in 8 drops | Won in 8 drops | Won in 8 drops | Won in 8 drops |
| Cavebots | ≥ 29 seconds | ≥ 29 seconds | ≥ 29 seconds | ≥ 29 seconds |
| Asteroid Capitalist | 520 dollars | 520 dollars | 570 dollars | 570 dollars |
| Sokoban | Solved in 5.0 s | Solved in 5.0 s | Solved in 5.0 s | Solved in 5.0 s |

| Public episode | Matching Mac controls | Matching Mac decision pictures | Matching Ubuntu controls | Matching Ubuntu decision pictures |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 149/149 | 149/149 | 149/149 | 149/149 |
| Blarglike | 149/149 | 149/149 | 149/149 | 149/149 |
| Cavebots | 149/149 | 149/149 | 149/149 | 149/149 |
| Asteroid Capitalist | 149/149 | 149/149 | 149/149 | 149/149 |

The Mac win-letter template missed the lettering in the Ubuntu Sokoban finish. I read “A Winner is You!” in the original Ubuntu frame, then ran English Tesseract on the entire image. It returned the same phrase, including punctuation. Both Ubuntu players produced that exact JPEG. To count the win, the scorer also required the accepted final arrow, the crate and goal aligned before the push, and a following win frame. [View the original Ubuntu picture](ubuntu-warehouse-win.jpg) · [Full OCR text and picture digest](ubuntu-win-text.json) · [Reproduce the reading](read_win.py)

Each 30-second episode drew 600 frames. The organizer delivered frames 1 through 596 in 149 four-frame packets before time expired. The four sessions yielded 19,072 delivered frames and 4,768 replies. Public scores in the table are screen readings, with the survival time shown as a lower bound. The hidden leaderboard evaluation is separate.

## Keep both cameras using less disk

The two Mac recordings went from **564.0 MB to 284.8 MB** of allocated JPEG storage, a **49.5% reduction**. The recorder found 2,135 matching JPEGs among 2,312 distinct files in the second player’s eight episodes. Every picture and both sets of manifests matched the ordinary recordings byte for byte. After deleting the test reference, all eight reconstructed experimental cameras could still be read and verified. The registered target was 20%. This measures image allocation on the Mac filesystem. Game logs, filesystem metadata and VPS disk use are outside that figure. [Allocated bytes by game](storage-mac.json) · [Storage protocol](storage-registration.md) · [Recorder implementation](../unfamiliar-paddle/play.py)

During a separate live 30-second Off Line run, the gateway delivered all 596 consecutive frames and got all 149 scheduled replies. The recorder physically shared **586 of 586** distinct JPEGs with the earlier run. It compares the bytes before sharing the file. Missing, different, unreadable and cross-device references fall back to the usual write. Treat the pictures in a completed recording as immutable. Removing either recording leaves the other readable. [Live camera evidence](live-storage.json) · [Fallback and independent removal tests](../unfamiliar-paddle/camera-storage/test_reference_camera.py)

## Reproduce

Download the three archives from the [mixed-practice release](https://github.com/lucronn/sdcp/releases/tag/mixed-practice-roster). Install the [pinned Python requirements](../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) and run `python verify.py ARCHIVE_DIRECTORY` from this directory. The verifier checks the published hashes, rebuilds the scores from original photos, checks the two Ubuntu notebook save layouts and reconstructs the Mac camera directories with and without sharing. Use a writable scratch filesystem that supports hard links. The verifier prints the allocated storage for that filesystem. [Archive sizes and hashes](archives.json) · [Independent scoring code](audit.py) · [Storage measurement](storage.py)

To run a new comparison on Ubuntu, dispatch the [mixed practice workflow](https://github.com/lucronn/sdcp/actions/workflows/mixed-practice-roster.yml). Camera sharing is enabled for new runs and can be switched off for a baseline. For a standalone recording pass `--reuse-camera EARLIER_EPISODE/pictures` to [the practice recorder](../unfamiliar-paddle/play.py). For a local eight-episode pair use `session.py --share-cameras`. An earlier recording on the same filesystem permits sharing. The [hosted verification workflow](https://github.com/lucronn/sdcp/actions/workflows/verify-mixed-practice.yml) reruns the checks on Linux.

To re-read the Linux win picture, install `tesserocr==2.13.0` and pass `--tessdata DIRECTORY` to the verifier with the [pinned English model](https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/87416418657359cb625c412a48b6e1d6d41c29bd/eng.traineddata) in that directory.
