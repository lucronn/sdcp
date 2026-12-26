# One more frame before the flap

On the March 11 course, the two notebooks received the same picture at **12.60 seconds**. The previous player queued its flap after one frame. The revised player waited two. At 20 camera frames per second the difference is **50 milliseconds**. The previous player hit the upper pipe at 13.85 seconds with one point. The revised player passed it and scored four points in the same life. The March 5 score also went from zero to four. [Watch the matched original cameras](../../../../media/practice-demos/flap-clearance/one-camera-frame.mp4) · [Previous matches](../results.json)

A tap gives the bird an upward impulse. After an acknowledged tap, the player reads the launch frame and measures the rise until the bird starts falling again. For a narrow opening, it compares the space below the bird when it flaps with the space above it at the top of its arc. A missing launch picture or a refused command cannot supply a measurement. [Participant source](flap_flight.py) · [Timing tests](test_flap_window.py)

The first game uses the same one-line restart repair on both sides. The independently authored game runs unchanged. The registered comparison uses nine earlier courses and four previously unplayed seed and viewport combinations. [Test conditions](registration.md) · [Exact cases](cases.json) · [Restart repair](../../repair_restart.py)
