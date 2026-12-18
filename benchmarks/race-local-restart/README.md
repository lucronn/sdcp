# Restarting a race while GPT is busy

The starting screen and the finish screen both say “press space to start.” The candidate first has to see a road. It can then ask the notebook's local racing policy for a restart when two consecutive delivered pictures show the same score-card layout. Any model reply still pending belongs to the attempt that just ended.

Across **14,400 original frames from twelve races**, the reader found **40 of 40 finishes**. It raised no restart signal in **6,854 driving frames** or **96 opening frames**. Four of those races kept the complete strips actually delivered to the participant. All 17 finishes in those runs had a confirmed pair in a delivered packet. The other eight kept the original underlying frames and the current observation but did not record the delivered strip.

On the 85-point card, the first finish picture was frame 474. Frame 475 confirmed the layout. The participant received those pixels in its frame 476 callback, 0.10 game-seconds after the finish first appeared. [Archived frame and packet counts](archive-results.json) · [What the code checks](restart.py) · [Frozen live comparison](https://github.com/lucronn/sdcp/issues/11#issuecomment-7833629782)

With Pillow installed, run `python3 benchmarks/race-local-restart/archive_check.py` to recheck the archived recordings and `python3 benchmarks/race-local-restart/test_restart.py` to exercise delayed steering, delayed Space, missing pictures and an explicitly refused restart.
