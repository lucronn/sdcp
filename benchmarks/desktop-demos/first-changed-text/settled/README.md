# A redraw can beat the deletion to the screen

After Backspace, Mousepad first removed the mouse pointer from the text. The letters still said “tulip”. **16.6 ms later** the editor showed “tuli”. The old watch read the first redraw. The experimental reader waited until the printed line ending moved. The keys were used only by the grader to decide when the next edit began. [Original image sequence and readings](measurements.json)

![Two actual camera frames following the same Backspace](deletion.png)

| Exact words on the original 24 edits | Result |
| --- | ---: |
| Read the first visible change | 18/24 |
| Require the change to hold for 16 ms on two pictures | 12/24 |
| Read the first change to the printed line ending | 20/24 |

Waiting for two pictures missed real edits because the editor could finish drawing and stay still until the next key. The line-ending rule instead checks how far the ink extends from the left in each changed text band. A lone tall vertical stroke cannot trigger it. This recovered two Mousepad deletions with no previously correct words lost. Four focal readings still missed. [Fixed-wait registration](registration.md) · [Line-ending registration](edge-registration.md)

On six separately frozen Linux recordings, the two readers tied at **12/12** focal edits. The candidate missed its target of one additional correct word. Across the other 52 key intervals in those recordings, it improved from 40 to 41 exact words. Those results are reported separately. The ordinary desktop reader still uses the immediate change mode. [Frozen archives](separate-archives.json) · [Experimental reader](line_end.py)

Download the bounded camera archive and run `python3 check.py` with Pillow. It independently replays the conditions for all 184 key intervals and checks the stored image bytes. With `tesserocr==2.13.0` and the pinned English model, use `python3 check.py --ocr PATH_TO_TESSDATA` to regenerate all readings. The 16 ms checks use the time of an actual second presentation. [Original bounded pictures](camera.zip) · [Verifier](check.py) · [OCR model and earlier control](../README.md)
