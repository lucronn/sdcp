# Regrading repeated Echo Vault score crops on Ubuntu

This benchmark replays the score reader on the original 60-second Mac organizer recordings of seed 2213095047. It keeps an output row for every frame and independently checks the peak against the three photographed outcomes. The two programs ran on Ubuntu x86-64 with Tesseract 5.3.4 and one OpenMP thread per scoring process. The timings cover the offline scoring step. [Original game comparison](https://github.com/lucronn/sdcp/tree/2b6a5a9143bd3ac9faad4eb6cc9a30dac082f8a4/benchmarks/ranked-vision/dec31/combined-opening-and-four-specialists)

From a copy of this directory, extract the 66 registered PNG paths and run the comparison with Python 3.11 or later. It checks Tesseract launches, matching filenames with different scores, blank crops and corrupt inputs. The script writes its own timing measurements in that copy.

```sh
tar -xzf score-crops.tar.gz
python3 measure.py
```
