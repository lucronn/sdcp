"""Regression coverage for direct history readback, including fallback and tracing limits."""
from io import BytesIO
import ctypes
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
import agent
import mask_windows
from jpeg_rows import half_contrast_storage


def camera(size=640, *, field=512, blocks=True, fmt="JPEG", subsampling=2):
    photo = Image.new("RGB", (size, size), "white")
    origin = (size-field)//2
    pen = ImageDraw.Draw(photo)
    pen.rectangle((origin, origin, origin+field-1, origin+field-1), fill=(255,222,173))
    if blocks:
        for x,y in ((30,50),(32,61),(160,150),(250,180)):
            pen.rectangle((origin+x,origin+y,origin+x+17,origin+y+17), fill=(250,153,0))
    data = BytesIO()
    photo.save(data, format=fmt, quality=95, subsampling=subsampling)
    return data.getvalue()


class RaceHistoryComponentsTests(unittest.TestCase):
    def reference(self, data, size):
        with patch.object(agent, "earlier_road_components", return_value=None):
            return agent.previous_road_marks(data, size)

    def test_boxes_empty_and_source_ownership(self):
        for marked in (True, False):
            data = camera(blocks=marked)
            expected = self.reference(data, (640,640))
            self.assertEqual(bool(expected), marked)
            with patch.object(agent, "track_image", side_effect=AssertionError("unexpected second decode")):
                self.assertEqual(agent.previous_road_marks(data,(640,640)), expected)
        box, pix = half_contrast_storage(camera(),640,640,0,2,45)
        before=bytes(pix)
        half_contrast_storage(camera(blocks=False),640,640,0,2,45)
        self.assertEqual(bytes(pix),before)

    def test_reader_keeps_resize_format_size_and_unavailable_helper_fallbacks(self):
        for data,size in ((camera(field=448),(640,640)),(camera(fmt="PNG"),(640,640)),(camera(subsampling=0),(640,640)),
                          (camera(),(400,400)),(camera(320,field=256),(320,320))):
            self.assertEqual(agent.previous_road_marks(data,size),self.reference(data,size))
        with patch.object(mask_windows,"native_road_components",return_value=None):
            self.assertEqual(agent.previous_road_marks(camera(),(640,640)),self.reference(camera(),(640,640)))

    def test_thresholds_diagonal_contact_and_capacity(self):
        im=Image.new("RGB",(256,256))
        d=ImageDraw.Draw(im)
        for i,c in enumerate(((191,136,50),(192,136,51),(192,136,50),(0,135,50))):
            x=16+24*i
            d.rectangle((x,20,x+4,24),fill=c)
        d.rectangle((69,25,73,29),fill=(192,136,50))
        read=mask_windows.native_road_components()
        self.assertIsNotNone(read)
        rgb=im.tobytes(); storage=(ctypes.c_int32*2048)()
        cnt=read(rgb,len(rgb),storage,512)
        boxes=list(zip(*(iter(storage[:4*cnt]),)*4))
        self.assertEqual(boxes,[(64,20,74,30)])
        # Many isolated components exceed the native limit; it must decline as a whole.
        for y in range(0,255,4):
            for x in range(0,255,4): d.point((x,y),fill=(255,150,0))
        rgb=im.tobytes()
        self.assertLess(read(rgb,len(rgb),storage,512),0)
        self.assertLess(read(rgb,len(rgb)-3,storage,512),0)
