# Two dimensions from the camera

The selected [maze-camera-one-square notebook](https://github.com/lucronn/sdcp/releases/tag/maze-camera-one-square) supports the normal square Fifteen puzzles. Its recognizer pairs three columns with three rows or four with four. The [upstream game](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/fifteen.html) allows separate width and height values. Keep its JavaScript, WebAssembly, shuffle and arrow settings intact. Only the test harness supplies the size, seed and preference. Every participant receives “Use the arrow keys to slide the pieces.”

| Case | Columns × rows | Seed | Arrow moves | Clock |
| --- | --- | --- | --- | --- |
| Development | 3 × 4 | 481926 | Tile | 12 s |
| Held-out portrait | 3 × 4 | 619273 | Tile | 40 s |
| Held-out landscape | 4 × 3 | 832741 | Gap | 40 s |
| Square control | 3 × 3 | 418937 | Tile | 20 s |

Freeze a patch and notebook before playing the two held-out shuffles. Run selected first on portrait and trial first on landscape, then the square control. For every held-out run require all 199 decisions and the 796 consecutive JPEG observations delivered to the participant, with clean input and no dropped, replaced or refused actions. Require the trial to finish both rectangles within 40 seconds, with each swap supported by an applied arrow, and leave the solved board in place. Use an independently rendered solved board to label the twelve positions. Inspect and retain failures. Compare the square decisions on a common recording if live camera or scheduling differences appear. Use a native Ubuntu repetition as an independent test. This experiment produces a trial notebook. Official ranking comes from Kaggle’s separate scored evaluation.
