from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from PIL import Image, ImageDraw, ImageOps
import button_print as bp


def strokes(clipped):
    im=Image.new("L",(72,24),220)
    d=ImageDraw.Draw(im)
    for x in (14,23,31,42):
        d.rectangle((x,5,x+2,17),fill=20)
    d.rectangle((32,12,34,23 if clipped else 20),fill=20)
    return im


class ClippedPrint(TestCase):
    def test_separated_strokes_must_reach_the_edge(self):
        for im in (strokes(True),ImageOps.invert(strokes(True)),ImageOps.flip(strokes(True))):
            self.assertTrue(bp.clipped_print(im))
        self.assertFalse(bp.clipped_print(strokes(False)))
        self.assertFalse(bp.clipped_print(Image.new("L",(50,8),90)))
        strip=Image.new("L",(72,24),220)
        ImageDraw.Draw(strip).rectangle((7,4,66,23),fill=20)
        self.assertFalse(bp.clipped_print(strip))

    def test_coordinates_stay_inside_the_same_face_on_decoder_fallback(self):
        im=Image.new("RGB",(320,200),"#393f4c")
        data=BytesIO();im.save(data,format="JPEG")
        with patch("jpeg_rows.read_regions",return_value=None) as read:
            enlarged,=bp.label_regions(data.getvalue(),im.size,[(40,25,140,75)],inset=(.04,.06))
        self.assertEqual(read.call_args.args[-1],[(44,28,136,72)])
        self.assertEqual(enlarged.size,(92,44))

    def test_second_truncated_read_withholds_before_ocr(self):
        face=(10,10,80,35)
        with patch.object(bp,"button_faces",return_value=[face]), \
             patch.object(bp,"label_regions",side_effect=([strokes(True)],[strokes(True)])) as take, \
             patch.object(bp,"inspect_label") as scan:
            self.assertEqual(bp.locate_printed_button(b"",Image.new("RGB",(100,50)),"word",None),(True,None))
        self.assertEqual(take.call_count,2)
        scan.assert_not_called()
