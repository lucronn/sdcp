"""Reuse image preprocessing across label lookups during one flight decision."""
from pathlib import Path
import sys


def apply(path):
    text=path.read_text()
    def replace(old,new):
        nonlocal text
        if text.count(old)!=1:
            raise ValueError("Source does not match the flight label-reader baseline")
        text=text.replace(old,new)

    replace("def color_label_candidates(image, gray, background, shapes, letters, serif):",
            "def color_label_planes(image, gray, background):")
    replace("        score, bounds, _, readings = print_match(plane, shapes, letters, serif)\n",
            """        yield box, plane


def color_label_candidates(image, gray, background, shapes, letters, serif, *, planes=None):
    if planes is None:
        planes = color_label_planes(image, gray, background)
    for box, plane in planes:
        score, bounds, _, readings = print_match(plane, shapes, letters, serif)
""")
    replace("""def locate_game_label(image, word):
    gray = image.convert('L')
    background = gray.filter(ImageFilter.BoxBlur(4))
    masks = (ImageChops.subtract(gray, background), ImageChops.subtract(background, gray))
    shapes, print_shapes, serif = label_shapes(word)
    found = []
    for layer in masks:
        mask = layer.point(threshold(19))
        for l, t, r, b in component_boxes(mask, join_letters=True):""", """def game_label_planes(image):
    gray = image.convert('L')
    background = gray.filter(ImageFilter.BoxBlur(4))
    masks = []
    for layer in (ImageChops.subtract(gray, background), ImageChops.subtract(background, gray)):
        mask = layer.point(threshold(19))
        masks.append((mask, tuple(component_boxes(mask, join_letters=True))))
    colors = tuple(color_label_planes(image, gray, background)) if image.mode == 'RGB' else ()
    return gray, background, masks, colors


def shared_game_label_reader():
    # A stopped frame may be checked at two sizes. Both views belong to this
    # decision and can be dropped as soon as the participant returns its action.
    views = {}
    def locate(image, word):
        key = id(image)
        if key not in views:
            views[key] = (image, game_label_planes(image))
        return locate_game_label(image, word, prepared=views[key][1])
    return locate


def locate_game_label(image, word, *, prepared=None):
    gray, background, masks, colors = prepared if prepared is not None else game_label_planes(image)
    shapes, print_shapes, serif = label_shapes(word)
    found = []
    for mask, boxes in masks:
        for l, t, r, b in boxes:""")
    replace("color = sorted(color_label_candidates(image, gray, background, print_shapes, letters, serif))",
            "color = sorted(color_label_candidates(image, gray, background, print_shapes, letters, serif, planes=colors))")
    replace("return self.flap.decide(obs, game_thumbnail, component_boxes, locate_game_label)",
            "return self.flap.decide(obs, game_thumbnail, component_boxes, shared_game_label_reader())")
    path.write_text(text)


if __name__=="__main__":
    apply(Path(sys.argv[1]))
