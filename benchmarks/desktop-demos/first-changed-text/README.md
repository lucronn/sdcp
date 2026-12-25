# Reading the word on the first changed frame

When the last letter appears, SDCP’s original watch can return a picture of just that letter. The new watch uses unchanged letters from the same captured line. In one Mousepad recording the earlier crop read `p|`. The new reader returned `tulip`. [16-second comparison](comparison.mp4) · [Original comparison still](comparison.png)

## Separate editor recordings

On twelve fresh-to-this-reader archived runs from Mousepad and GNOME Text Editor, the evaluator located the first changed camera picture following a final letter and a backspace. All 24 opportunities count. Ordinary OCR had the entire 256 × 256 area from the right moment. Each method used the same English Tesseract reader.

| Reading method | Expected word found | Median local processing | Median pixels sent to OCR |
| --- | ---: | ---: | ---: |
| Full selected area | 4/24 | 38.7 ms | 65,536 |
| Full-width band around the edit | 4/24 | 3.2 ms | 6,144 |
| Band with a separate moving stroke identified | 18/24 | 3.1 ms | 1,368 |

The original changed-pixels output, given the same OCR engine, recovered 0/24 complete words. The new watch recovered all 12 additions and 6 of 12 deletions. A new picture can arrive after a key-down while the old word is still visible. OCR also misread letters next to the cursor. Every missing or extra punctuation mark counts as an error. Comparisons ignore letter case. The native PNG remains available for inspection. [All 24 first changes and OCR readings](holdout.json) · [Three rotated warm runs per method and case](controls.json)

I reran the 24 published editor changes through the current Mac code. All 72 readings across the three methods matched the originals. Median local processing on this repeat was **62.1 ms** for the full area, **5.7 ms** for the text band and **5.3 ms** after isolating the moving stroke. Both the original timings and this repeat start with the native pixels in memory. [All three timing rotations for every edit](repeat.json)

I reran the current desktop reader on 24 saved edits from two Linux text editors. The same OCR engine found the expected word **4/24** times reading the whole selected area. Reading just the changed line still got **4/24**. When SDCP used the previous picture to isolate the moving cursor stroke, it got **18/24**. Median local processing fell from **36.6 ms to 2.8 ms**. Six edits still failed. I timed three rotated warm reads per edit on the Mac, starting with the native pixels already in memory. All 72 combinations of image region and text matched the earlier outputs. To repeat this with the SDCP environment and native English OCR worker, run `python time_saved_edits.py /path/to/sdcp output.json`. [Every timing](dec-25-repeat.json) · [Rerun the production reader](time_saved_edits.py)

## What changed in SDCP

The guest still compares only an explicitly requested region on a visible surface. Once a change is verified, it looks outward for matching blank or repeated rows that bound the line. If both observations show the same thin vertical stroke at opposite ends of a separate edit, with empty space to its right, the host can read the pixels to the left of that stroke. The viewer labels that reading and displays the original band including the stroke. It never edits punctuation out of the OCR string. Each watch read its original baseline and the changed revision exactly once. Surface, run or continuity loss interrupts the watch. [Pixel code](reader.py) · [Guest, host and viewer changes](watch.patch) · [File digests](code-hashes.json)

I developed the line reader on a separate set of 12 edits. Taking the surrounding line alone read 4/12 exact words. Accounting for the moving stroke read 12/12 on those same cases. The independent 24-case result above is the generalization check. On two further multi-line GNOME documents, the reader retained an appended period, apostrophe, comma and hyphen. [First pass](first-pass.json) · [Development cases](development.json) · [Punctuation readings](punctuation.json)

## Reproduce

The two zip files contain the complete native before/after regions and both outputs from each of the 36 comparisons. Install Pillow and run `python3 verify.py` to check hashes, geometry, capture counts and scores. To regenerate every OCR string in the 24-case comparison, install `tesserocr==2.13.0` and run `python3 verify.py --ocr PATH_TO_TESSDATA`. The recorded engine was Tesseract 5.5.4 with the English **fast** model. The verifier checks the model digest before use. [Native source pairs](source-pairs.zip) · [Watch output PNGs](watch-patches.zip) · [Replay verifier](verify.py) · [Pinned English model](https://github.com/tesseract-ocr/tessdata_fast/blob/87416418657359cb625c412a48b6e1d6d41c29bd/eng.traineddata)

The original editor pictures and key-event references came from stock Linux guests. The integration replay supplied those exact bytes to the production guest watch and host reader on an Apple silicon Mac, with local playback clocks and transport. Timing starts with native bytes in memory. The guest, host and viewer changes have been exercised locally. Live VPS latency and contest scores require separate runs. [Tracking issue](https://github.com/lucronn/sdcp/issues/192)
