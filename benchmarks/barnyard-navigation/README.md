# Steering by a crate in Barnyard Brimstone

I tried SDCP on the browser FPS in the public desktop VM. It pressed Play, strafed in the arena and found its starting view again from both directions. The landmark started at horizontal pixel **124** in a 250-pixel crop. After the left strafe it settled at **125**. After the right strafe it settled at **124**. A second measurement on the crate’s vertical edge finished one pixel from its start on both trials. [Play Barnyard Brimstone](https://magadeath.ai.studio/) · [Live VM desktop](https://vps398.pomelohost.com/) · [Measurements](results.json)

![The starting view, the initial movement and the return in both directions](crate-return.png)

The controller chose a textured patch from the game picture. After each physical key release, it found the patch again in a fresh compositor crop and used its horizontal error to choose the next key and hold time. In both trials the first correction still showed motion in the old direction. The next two corrections brought the crate back. This measures the visible alignment of one landmark. [Left trial](settled-left.json) · [Right trial](settled-right.json) · [Landmark measurement](measure.py)

I first tested which movement was visible. In a 250 × 170 crop, **0.34%** of sampled pixels changed during an idle interval, **25.93%** after a left strafe and **13.70%** after a right strafe. Both keys were held for about 0.42 seconds. The browser viewer separately received 29 video frames by 9.99 seconds and showed eight distinct samples of a second patch. [Idle](arena-idle.json) · [Left](arena-left.json) · [Right](arena-right.json) · [Public viewer samples](spectator.json)

The first Chromium launch could not create a WebGL 2 context. The VM’s configured SwiftShader renderer loaded the game. I excluded two early key presses on the animated title screen. Three later attempts stopped before moving because the reference was obscured, the respawn screen was up, or the new arena was still moving. I kept those records. The first round showed zero points. [Obscured seam](return-left.json) · [Respawn](bands-left.json) · [Unsettled view](texture-left.json) · [Round HUD](arena-status.png)

With Python and Pillow installed, run `python benchmarks/barnyard-navigation/verify.py` to check the crops, input receipts, recovered positions and viewer samples. The checker also follows an edge above the patch used by the controller. [Verification code](verify.py)
