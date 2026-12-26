# One notebook plays Dinosaur and Fifteen

The earlier practice download cleared 44 cactus groups on the original Dinosaur course. It solved the 4×4 Fifteen shuffle 462817 in 57 slides. The runner and puzzle improvements had shipped separately. This release combines them. One notebook process played two 90-second practice episodes, receiving game images, available controls and input acknowledgments. Neither episode supplied the game title or genre. [Watch the 24-second recording](../../../media/practice-demos/runner-and-fifteen/two-games.mp4) · [Original runner comparison](../../dinosaur-runner/approach-timing/) · [Original puzzle comparison](../../numbered-tiles/keyboard-shortcuts/confirmed-route/)

| Host and notebook | Game order | Cactus groups | First collision | Confirmed slides | Solved |
| --- | --- | ---: | ---: | ---: | ---: |
| [Mac, release](mac-runner-first.json) | Dinosaur → Fifteen | 70 | 85.35 s | 55 | 22.4 s |
| [Mac, downloaded from Kaggle](mac-kaggle-board-first.json) | Fifteen → Dinosaur | 70 | 85.35 s | 55 | 22.4 s |
| [Ubuntu x86-64, rebuilt from source](ubuntu-camera.json) | Fifteen → Dinosaur | 70 | 85.35 s | 55 | 22.2 s |

Each game delivered 1,796 camera frames over 449 decisions. Each of the 448 actions with a subsequent observation had an input receipt by the next decision. The runner result counts visible obstacle groups that passed behind the player before the first collision. The puzzle measurement requires a legal swap into the empty cell and a visibly solved board. Each pair of episodes shared a live notebook process and port. [Checks registered before play](registration.md) · [Original cameras and organizer records](https://github.com/lucronn/sdcp/releases/tag/runner-and-fifteen) · [Native Linux job](https://github.com/lucronn/sdcp/actions/runs/52006640482)

The [first Ubuntu run](ubuntu-first-attempt.json) completed both games, but the Mac reference image could not identify the initial Ubuntu board. The Ubuntu digit reference comes from a [separate, earlier solved-board recording](reference-ubuntu/source.json). It reproduced that recording’s 55 slides and 22.2-second finish before the repeat. The second run retained the full camera archive before scoring.

Both patch orders produced the same 323 participant source files and identical notebook bytes. The installed package passed 948 tests. Replaying six historical recordings through a single instance reproduced all 2,544 reference actions. [Build receipts](builds.json) · [Packet replay](replay.json)

Kaggle completed a private version 1 save. All 27 returned cells matched and all seven native helpers matched the previously verified Linux binaries. The API serialized 997,172 bytes. The downloaded notebook played the four public starter openings for 30 seconds each. Every one of the 596 decisions and corresponding game pictures matched the previous Kaggle-built release. These are practice measurements. [Save receipt](kaggle/hosted.json) · [Compiled helpers](kaggle/helpers.json) · [Serialized request size](serialization.json) · [Starter results](starters.json) · [Verified practice download](selection.json)

## Reproduce

The [Linux workflow](../../../.github/workflows/combined-runner-tiles.yml) invokes [native.py](native.py) with a new output directory. It fetches both frozen parent sources and the organizer, checks their digests, builds and plays the live games, and writes the original camera archive. The [fixture manifest](fixture.json) pins the assets. The [release manifest](archives.json) gives the size and SHA-256 of each public download.

To rescore a recording, extract its release archive into a new directory. Run the following from this study directory with the workflow dependencies installed and paths from the Linux build. Supply the notebook digest from the corresponding table row's measurement. Use `--reverse` for a recording that starts with Fifteen. For the Ubuntu recording, use `reference-ubuntu` in place of `reference`.

```sh
python audit.py CAMERA_DIR BUILD/candidate/installed BUILD/mixed-kit reference NOTEBOOK_SHA256
```

[starters.py](starters.py) takes the previous release’s `mac-returned-stock.tar.gz` and this release’s `returned-starters.tar.gz`. It checks both identities, each control, picture hash, input receipt and organizer result. [Previous release](https://github.com/lucronn/sdcp/releases/tag/fifteen-kaggle-package)
