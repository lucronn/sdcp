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

## Reproduce the check

Start with a separate copy of the [faint-piece-colors practice source](https://github.com/lucronn/sdcp/releases/download/faint-piece-colors/practice-source.tar.gz) and the public [competition kit](../../submission-output/public-roster/hosted-linux/inputs.json). Check the archive and modified file hashes against [the tested build](scores/tested.json). Use the paths to that source and the kit for SOURCE and KIT below. Run these commands from this directory.

```sh
patch -d "$SOURCE" -p1 -i "$PWD/race-finish.patch"
python3 -B check_finish.py "$SOURCE" "$KIT" "rebuilt" crash stock a b
python3 -B finish_film.py "$SOURCE" "$KIT" "last-point.mp4"
```

The source patch applies to the practice observer and its tests. The competition notebook rebuilt byte for byte. The packaged source passed 1,014 tests including the three new cases. The development checkout passed 993. Each replay checks the archive, original request bytes, pictures, actions, decision grid, stripe readings and peak photograph. [Replay code](check_finish.py) · [Video generator](finish_film.py) · [Steering test](protocol.md)
