# How far was the next battery?

I gave the selected notebook and a trial version ten minutes each on the same two public mazes. The trial changes one decision on retries. When it is about to take the stairs with 12–25 charges, it can spend up to five moves trying to intercept a nearby flower. A harvest recharges the battery. The original movement policy resumes after the short attempt.

## Read the evidence

The comparison contains the seeds, notebook hashes, score peaks, original pictures and the first input where the versions differed. Each compressed CSV has one row per observed decision, including its source image hash, visible counters, requested key and the receipt for the previous action. [Comparison data](comparison.json)

Run the check from the repository root with Python 3.10 or later and Pillow installed.

```sh
python3 benchmarks/maze-exits/check.py
```

The checker reads the maze tiles and the four counters from each retained JPEG. It counts legal steps and treats the stairs as the end of the room. To calculate how much charge can reach the next floor, it tries paths through the stationary batteries on the screen. Ordinary movement costs one charge. Landing on an unused battery adds five net, capped at 49 after the step. Moving flowers are counted separately from this route calculation. [Pixel reader and route calculation](maze_pixels.py)

I set the selection thresholds before playing the trial. April had to reach at least floor 15 and beat 252 points. September had to reach at least 264. Both pairs needed matching openings, a complete decision grid, clean delivery and an acknowledged first changed move on an identical picture. The scores are readings from the local practice HUD. [Progress and selection](../../PROGRESS.md)
