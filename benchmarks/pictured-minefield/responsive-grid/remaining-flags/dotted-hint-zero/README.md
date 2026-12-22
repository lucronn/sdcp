# Reading the zero on the last hint

On the Ubuntu 459 × 773 board, both earlier notebooks stopped with 17 safe squares open and three visibly flagged mines. The hint button showed a dotted zero. The player could read the third flag, but it could not read the zero needed to confirm that the last hint had been spent. [Original camera](last-picture.jpg) · [Registered test](registration.md)

The single-change notebook passed all 618 packaged tests. On the recorded Linux game it matched the first 49 moves and then chose the fifth square in the top row at 10.0 seconds. [First different decision](first-new-reply.json)

On a Mac with the same practice seed, viewport and Chromium version, the opening image differed from Ubuntu's. Both Mac notebooks clicked the fifth square at 10.0 seconds. The next picture showed it open at 10.3 seconds. Both ended with 73 safe squares, three flags and all 299 decisions. The two registered Ubuntu games check the effect on the original rendering and on a second board. [Mac moves and camera hashes](mac-comparison.json) · [Ubuntu calibration](https://github.com/lucronn/sdcp/actions/runs/51141898492) · [Second Ubuntu board](https://github.com/lucronn/sdcp/actions/runs/51141903173)

On the original Ubuntu board, recognizing the zero increased the number of safe squares opened from **17 to 73**. The first extra click came at 10.0 seconds and the picture showed the open square at 10.3. On the fresh 443-pixel board both players opened **47**, placed three flags and made the same 299 decisions. Neither board showed a win. All four games drew 1,200 frames. [Both original Ubuntu results](linux-games.json)
