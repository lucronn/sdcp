import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image,ImageDraw
import agent


def camera(shift):
    image=Image.new('RGB',(256,256),(255,222,173))
    draw=ImageDraw.Draw(image)
    for x,y in ((40,26),(150,104)):
        draw.rectangle((x,y+shift,x+10,y+10+shift),fill=(255,128,0))
    out=BytesIO()
    image.save(out,format='JPEG',quality=95,subsampling=0)
    raw=out.getvalue()
    return raw,agent.race_colors(agent.track_image(raw)).hazards


def sample(positions,frames=(22,23,24)):
    images=[camera(y) for y in positions]
    final,mask=images[-1]
    return SimpleNamespace(frame=24,info={'fps':20,'grid_frames':4},image=final,
                           frames=[(f/20,img[0]) for f,img in zip(frames,images)]),mask


class ScrollTransitionTests(unittest.TestCase):
    def test_recent_native_motion_supersedes_the_grid_average(self):
        meter=agent.RaceScroll()
        meter.observe(camera(0)[1],20)
        obs,mask=sample((12,20,28))
        self.assertEqual(meter.observe(mask,24,obs),8)
        self.assertEqual(meter.pending,7)

    def test_stale_missing_and_disagreeing_intervals_keep_the_grid_rate(self):
        for positions,frames in (((12,20,28),(21,23,24)),((20,28),(23,24)),((12,15,28),(22,23,24))):
            with self.subTest(positions=positions,frames=frames):
                meter=agent.RaceScroll()
                meter.observe(camera(0)[1],20)
                obs,mask=sample(positions,frames)
                self.assertEqual(meter.observe(mask,24,obs),7)

    def test_stable_ordinary_rate_avoids_extra_decoding(self):
        meter=agent.RaceScroll()
        meter.observe(camera(0)[1],20)
        obs,mask=sample((12,18,24))
        with patch.object(agent,'previous_road_marks',side_effect=AssertionError('stable road read a second picture')):
            self.assertEqual(meter.observe(mask,24,obs),6)
        meter.reset()
        self.assertEqual(meter.observe(mask,24,obs),6)
