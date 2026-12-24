from io import BytesIO
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw
from agent import UnfamiliarGame, component_boxes
from flash_sequence import MenuGrowingPattern, WAIT


def picture(dy=0, lit=None, count=4, swap=False):
    im=Image.new("RGB",(360,320),(8,35,55))
    draw=ImageDraw.Draw(im)
    spots=[(85,85),(210,85),(85,195),(210,195),(6,150)]
    colors=["red","blue","orange","green","purple"]
    if swap:
        colors[:2]=colors[:2][::-1]
    for i,((x,y),color) in enumerate(zip(spots[:count],colors)):
        draw.rectangle((x,y+dy,x+65,y+dy+65),fill="#091c32" if i==lit else color)
    stream=BytesIO()
    im.save(stream,format="JPEG",quality=92)
    return stream.getvalue()


class MenuPatternTests(unittest.TestCase):
    def setUp(self):
        self.player=MenuGrowingPattern(component_boxes,lambda jpeg:(.42,.14))
        self.tick=0

    def send(self, images, ack=None):
        first=self.tick+1
        self.tick+=len(images)
        return self.player.decide(SimpleNamespace(frame=self.tick,elapsed_s=self.tick/20,
            image=images[-1],last_action=ack,info=dict(width=360,height=320,fps=20),
            frames=[(tick/20,image) for tick,image in enumerate(images,first)]))

    def start(self):
        self.assertEqual(self.send([picture(),picture()]),("click",{"x":151,"y":45}))
        return dict(tool="click",ok=True,run_frame=self.tick+1)

    def test_relocates_all_four_colors_before_answering(self):
        ack=self.start()
        # All four old centers are now on the background.
        self.assertEqual(self.send([picture(-60)],ack),WAIT)
        answer=self.send([picture(-60,lit=0),picture(-60)])
        self.assertEqual(answer[0],"click")
        self.assertTrue(85<=answer[1]["x"]<=150 and 25<=answer[1]["y"]<=90)

    def test_one_menu_receipt_cannot_validate_a_permutation_or_a_missing_frame(self):
        ack=self.start()
        self.assertEqual(self.send([picture(swap=True)],ack),WAIT)
        self.assertEqual(self.player.phase,"stopped")
        self.setUp()
        ack=self.start()
        self.tick+=1
        self.assertEqual(self.send([picture(-60)],ack),WAIT)
        self.assertEqual(self.player.phase,"stopped")

    def test_no_answer_after_rejected_mode_click(self):
        ack=self.start()
        ack["ok"]=False
        self.assertEqual(self.send([picture(-60),picture(-60,lit=1),picture(-60)],ack),WAIT)
        self.assertEqual(self.player.phase,"stopped")

    def test_missing_print_and_incomplete_or_extra_pad_withhold_start(self):
        for count in (3,5):
            self.assertEqual(self.send([picture(count=count)]*3),WAIT)
        self.setUp()
        self.assertEqual(self.send([picture(-95)]*3),WAIT)
        self.setUp()
        self.player.read_start=lambda image:None
        self.assertEqual(self.send([picture()]*3),WAIT)

    def test_requires_one_documented_pointer_start(self):
        goal="repeat the growing pattern of flashing pads in order."
        for opening,eligible in (("click forest mode to start.",True),("tap night mode to begin.",True),
                                 ("click easy mode or hard mode to start.",False),
                                 ("click easy mode to start. tap hard mode to start.",False),
                                 ("do not click easy mode to start.",False)):
            game=UnfamiliarGame()
            game.configure(opening+" click the colored pads in order.",goal)
            self.assertEqual(isinstance(game.flash,MenuGrowingPattern),eligible)
