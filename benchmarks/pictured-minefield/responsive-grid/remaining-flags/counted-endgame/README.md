# Counting the last two mines

On the recorded Mac board, the earlier notebook opened 73 safe squares. The clues identified 18 of the 20 mines. Nine covered squares were undecided, and only one pair could contain the last two mines without contradicting a number on screen. The new notebook chose its first additional square at 27.4 seconds on the original recording.

The player reads the full “Flags left:” label in either of two typefaces. It uses the original digit reader and checks the pictured count against the flags. At a stall with at most twelve undecided tiles, it tries the placements allowed by the printed total and every visible clue. It clicks only when every compatible placement leaves the target safe. The player does this locally using standard Python combinations.

The notebook rebuilt from the downloaded release and from the separately packaged source. All **622 tests** passed with six native helpers. The test for a new win uses the original one-minute game and camera. [Source changes](reader.patch) · [First-run criteria](registration.md) · [Notebook identities](builds.json)

The alternate lettering was generated from Courier Prime Regular. The builder checks the pinned source file before rendering the label. [Original typeface](https://github.com/google/fonts/blob/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/courierprime/CourierPrime-Regular.ttf) · [Lettering recipe](make_lettering.py) · [Font license](Courier-Prime-OFL.txt)
