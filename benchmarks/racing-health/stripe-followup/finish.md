# The point between two decisions

The game showed **1,909**. My practice log said **1,908**. Each decision came with four pictures. The scorer read the last one. The extra point appeared in the third. [Watch the 18-second replay](../../../media/practice-demos/racing-last-point/last-point.mp4) · [Frame numbers and hashes](film.json) · [Original comparison](../one-step-in-reserve/)

| Game frame | Time | On screen | Original reader | Revised reader |
| ---: | ---: | --- | --- | --- |
| 6,704 | 335.20 s | 1,908 | 1,908 | 1,908 |
| 6,705 | 335.25 s | 1,908 | | 1,908 |
| 6,706 | 335.30 s | 1,908 | | 1,908 |
| 6,707 | 335.35 s | 1,909 | | 1,909 |
| 6,708 | 335.40 s | Start screen | Unreadable | Unreadable |

The result card also shows 1,909. The digit reader rejected its first digit. At the transition from racing to the menu, the practice observer now checks the pictures that came with that decision. It verifies the timestamps and final image, then reads the intervening scores in order. The winning JPEG is frame 6,707. The card reading stays unknown. [Picture and digit check](../one-step-in-reserve/turn-photos.png) · [Scorer and regression tests](race-finish.patch)

I replayed **23,992 decisions** from eight ten-minute games. The revised observer read **five extra pictures** across the two race endings. All eight peak scores matched an independent pass over **95,968 pictures**. Seven kept their original peak and JPEG. The only change was that one point. The two readers saw exactly the same controls. The steering experiment still failed its original test. [Crash pair](scores/crash.json) · [Standard](scores/stock.json) · [A](scores/a.json) · [B](scores/b.json)

## Where the two machines first disagreed

I tested the practice observer through the normal game runner with the [one-step reserve notebook](https://github.com/lucronn/sdcp/releases/tag/reserve-racing-step) on layout 1758902611. The Mac run finished its first race with 1,900 points. Its first readable result card arrived on frame 6,701. The next control decision came three frames later. Both scoring methods reported 1,900. The revised observer saved that earlier card. All 1,679 scheduled replies arrived in the 336-second check. [Mac card](scores/mac.jpg) · [Mac measurements](scores/mac.json)

On Ubuntu I ran the same notebook for another 336 seconds through the practice gateway. Every one of the 1,679 decision pictures and commands matched the original Ubuntu race. Reading the last picture of each packet still gave 1,908. The revised observer caught **1,909 on frame 6,707** and saved the exact JPEG found in the archive. The digit reader still rejected the result card. [Live run](https://github.com/lucronn/sdcp/actions/runs/52074672961) · [Picture](scores/ubuntu.jpg) · [Measurements](scores/ubuntu.json) · [Run comparison](scores/live-comparison.json)

The Mac and Ubuntu runs shared an opening layout, a notebook and fifteen initial controls. At the next decision, 3.20 seconds into play, both screens showed 16 points on green. The Ubuntu driver pressed Up for four ticks. The Mac driver waited. [Mac controls](scores/mac-first-turns.json) · [Mac image](scores/mac-64.jpg) · [Ubuntu image](scores/ubuntu-64.jpg)

![The center of the car moves by one row when the outlined colors change.](scores/two-pixels.png)

I replayed the first fifteen Ubuntu requests and kept the queued keys, clock and previous pictures fixed. Substituting the Mac picture at frame 64 reproduced the Mac move. The car detector samples an 11 × 13 rectangle. It centered that rectangle one row lower on the Mac image and counted 78 filled pixels instead of 70. With the road and position held fixed, 77 filled pixels produced four Up ticks and 78 produced a hold, on either picture.

I then exchanged the RGB values at three positions on the boundary between blue and black in the normalized 256 × 256 image. I tested all eight subsets in each direction. Any one of the three preserved the original move. Any pair shifted the detector by one row and reversed the move. The two runs differed on 455 of 1,679 decisions. This experiment isolates the first of those differences. [All 16 observations](scores/first-split.json) · [Diagnostic](first_split.py)

Run `python3 -B first_split.py RESERVE_SOURCE KIT two-pixels.png` with the source from the reserve notebook release and the same organizer kit to repeat the image exchange. The program downloads the verified Ubuntu recording and reads the Mac opening from this directory.

## Reproduce the check

Start with a separate copy of the [faint-piece-colors practice source](https://github.com/lucronn/sdcp/releases/download/faint-piece-colors/practice-source.tar.gz) and the public [competition kit](../../submission-output/public-roster/hosted-linux/inputs.json). Check the archive and modified file hashes against [the tested build](scores/tested.json). Use the paths to that source and the kit for SOURCE and KIT below. Run these commands from this directory.

```sh
patch -d "$SOURCE" -p1 -i "$PWD/race-finish.patch"
python3 -B check_finish.py "$SOURCE" "$KIT" "rebuilt" crash stock a b
python3 -B finish_film.py "$SOURCE" "$KIT" "last-point.mp4"
```

The source patch applies to the practice observer and its tests. The competition notebook rebuilt byte for byte. The packaged source passed 1,014 tests including the three new cases. The development checkout passed 993. Each replay checks the archive, original request bytes, pictures, actions, decision grid, stripe readings and peak photograph. [Replay code](check_finish.py) · [Video generator](finish_film.py) · [Steering test](protocol.md)
