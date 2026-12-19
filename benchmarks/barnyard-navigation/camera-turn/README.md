# Steering the camera by a brick wall

I asked SDCP to move a building corner 26 pixels left in Barnyard Brimstone, then put it back. It moved **25 pixels** and returned to **the exact starting pixel**. The whole turn took **4.44 seconds** on the VM. [Watch the replay](turn.gif) · [Play the game](https://magadeath.ai.studio/)

![The corner starts at 164, moves to 155 and 139, then returns to 164](turn.gif)

SDCP made one small mouse movement and looked at how far the wall moved. That measurement told it how much farther to turn. It checked the new view before choosing the return movement. A second building edge, outside the area used to steer, also returned to its starting pixel. The VM sent all three movements through its Linux input device.

The first attempt stopped when a bright object passed in front of the corner. The reader had picked up the object's edge. I changed it to require the brick colour in two fresh views. The archive includes the stopped attempt and the fresh run with that change. This was one requested turn against one building.

In the earlier round, a 24-count mouse move shifted the desktop pointer 24 pixels while a wall stayed put. In this round, SDCP clicked inside the playfield first. The same move shifted two building edges **29 and 35 pixels** while the pointer stayed fixed. A 12-count move in the other direction shifted them **16 and 18 pixels**. [Earlier round](../arena-controls) · [Measurements](results.json)

With Python and Pillow installed, run `python check.py` here. The checker reopens the original crops, matches each input receipt to the following game pictures, measures both buildings and recomputes the two steering decisions. [Checker](check.py) · [Original pictures, input receipts and VM scripts](originals.tar.gz)
