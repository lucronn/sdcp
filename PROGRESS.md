# Progress log

## Remembering a maze room

I tested whether the agent could use what happened on its last visit to a room. On the October practice maze, its best score in ten minutes went from **110 to 192**. On the August maze, both versions scored **1,350** in four minutes and made the same 1,199 moves. The August run never restarted, so it couldn’t test the feature I was trying to measure. [See both routes through the first affected room](media/maze-room.png)

I kept the existing notebook selected. For the independent test I chose the maze order before playing. The trial needs to preserve the best overall score and improve the best score after two verified restarts by at least 5%.

## A model drives with two ways of seeing

I measured model latency on twelve identical pictures, then let both drivers race for a minute at a time. SDCP cut the median wait for a move from **1.83 s to 1.08 s**. The live scores were **46–80** and **85–84**, with the screenshot driver listed first. Each driver won once. [Watch the race](https://github.com/lucronn/sdcp/releases/download/race-comparison/same-model-race.mp4) · [Check the data](benchmarks/matched-turns.csv)

## Reading a selected desktop label

I shortened the setup for reading a selected area in a Linux window. Across eight trials per version, the median time to verify the first label fell from **945 ms to 471 ms**. Each trial then read a second label on the same connection and checked an empty box. Checking for a single visible color before OCR eliminated all eight false readings on those blanks. [Individual timings, recognized text and pixel hashes](benchmarks/desktop-reads.csv)
