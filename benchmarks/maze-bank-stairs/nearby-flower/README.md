# One step toward a nearby flower

The October player left a flower two steps away. The revised player allows one step toward it when the flower is beside the destination, a short intercept is possible and an immediate retreat would leave charge to spare. It sees the next picture before choosing another move. [Five-line change](route.patch)

On the original October picture the change turns the player up toward the flower. On the April and July pictures it keeps the prior stair directions. Both hosts built the same notebook, `aa171faf58e4a8ae5497fd7628613d049293b83b0d0091096d074f275fb5a1e8`. The Linux suite passed 355 tests. [Earlier choices](parent-junctions.json) · [Revised choices](candidate-junctions.json) · [Linux suite](linux-suite.txt)

I also gave each complete notebook the original JPEG and its preceding action receipt in a fresh Linux process. The public participant callback returned **left → up** in October, **down → down** in April and **left → left** in July. This single-picture replay starts with empty player memory. [All six replies](linux-callbacks.json)

To reproduce those replies, run `python junctions.py --pack-snapshots snapshots` in this directory. For each notebook and snapshot, run `python ../../maze-flower-on-battery-route/current-notebook/route-only/opening.py play NOTEBOOK SOURCE OFFICIAL snapshots/october.tar` in the practice environment, substituting April or July as needed.

The two full games will measure whether the move recovers the installed player's 2,200 on October 8 and preserves the April high of 10,320. Both are practice boards used in development. [Registered game order and targets](protocol.md)
