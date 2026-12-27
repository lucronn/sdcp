"""Locate a supported game-start label within one visibly filled button."""
import numpy as np
from PIL import Image


def button_interiors(image, components):
    size=(320,max(1,round(image.height*320/image.width)))
    small=image.convert("L").resize(size,Image.Resampling.BILINEAR)
    gray=np.asarray(small,dtype=np.int16)
    edge=np.concatenate((gray[0],gray[-1],gray[:,0],gray[:,-1]))
    mask=Image.fromarray((np.abs(gray-int(np.median(edge)))>46).astype(np.uint8)*255)
    for l,t,r,b in components(mask):
        w,h=r-l,b-t
        if (w*image.width/small.width < 50 or h*image.height/small.height < 20
                or not 1.6<=w/h<=12 or h>small.height*.23):
            continue
        if mask.crop((l,t,r,b)).histogram()[255] < .80*w*h:
            continue
        # Margins stay inside rounded ends and the top and bottom button strokes.
        box=tuple(round(v*s) for v,s in zip((l+w*.08,t+h*.18,r-w*.08,b-h*.18),
                                             (image.width/small.width,image.height/small.height)*2))
        yield box


def ink_bounds(crop):
    gray=np.asarray(crop.convert("L"),dtype=np.int16)
    baseline=np.median(gray,axis=1)[:,None]
    y,x=np.nonzero(abs(gray-baseline)>63)
    if len(x)<8:
        return None
    bounds=(int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1))
    l,t,r,b=bounds
    if min(l,t,crop.width-r,crop.height-b)<1 or b-t<5:
        return None
    return bounds


def play_prefix(crop,bounds):
    # A matching suffix such as "today's puzzle" must not hide a different verb.
    # Check the printed P bowl and narrow tall l before comparing the whole first word.
    from agent import label_shapes,print_match
    l,t,r,b=bounds
    gray=np.asarray(crop.convert("L"),dtype=np.int16)
    ink=np.abs(gray-np.median(gray,axis=1)[:,None])[t:b,l:r]>63
    bands=np.flatnonzero(np.diff(np.r_[False,ink.any(axis=0),False])).reshape(-1,2)
    if len(bands)<3:
        return False
    boundary=next((p for (_,p),(q,_) in zip(bands,bands[1:]) if q-p>=max(3,round((b-t)*.26))),None)
    if boundary is None or boundary<=bands[1][1]:
        return False
    a,z=bands[0]
    glyph=ink[:,a:z]
    occupied=np.flatnonzero(glyph.any(axis=1))
    glyph=glyph[occupied[0]:occupied[-1]+1]
    upper=glyph[:max(1,2*len(glyph)//3),glyph.shape[1]//2:]
    lower=glyph[-max(1,len(glyph)//4):,glyph.shape[1]//2:]
    a,z=bands[1]
    second=ink[:,a:z]
    tops=np.flatnonzero(second.any(axis=1))
    if (not upper.any() or lower.any() or z-a>max(3,.4*glyph.shape[1])
            or tops[0]>occupied[0]+1 or len(tops)<.86*len(occupied)):
        return False
    word=crop.crop((l-3,t-3,l+boundary+3,b+3)).convert("L")
    ref=label_shapes("Play")[1]
    sizes=(18,22)
    return all(print_match(word.resize((round(word.width*n/(b-t)),round(word.height*n/(b-t))),
                                       Image.Resampling.BICUBIC),ref,4)[0]<.41 for n in sizes)


def read_label(crop,locate,shapes):
    bounds=ink_bounds(crop)
    if bounds is None:
        return False
    l,t,r,b=bounds
    ratio=(r-l)/(b-t)
    height=b-t
    pad=max(2,round(height*.3))
    word=crop.crop((l-pad,t-pad,r+pad,b+pad))
    # The word reader groups nearby pixels on a discrete grid. Normalize the
    # ink height and require the whole inscription to agree at two sizes.
    scaled=[word.resize((round(word.width*size/height),round(word.height*size/height)),Image.Resampling.BICUBIC)
            for size in (16,18,20,22)]
    for label in ("Play today's puzzle","Play","Start"):
        outlines,_,_=shapes(label)
        if not any(.78*aspect<=ratio<=1.24*aspect for _,aspect in outlines):
            continue
        hits=0
        for image in scaled:
            point=locate(image,label)
            if point is None:
                continue
            if abs(point[0]-.5)<=.045 and abs(point[1]-.5)<=.12:
                hits+=1
                if hits==2:
                    return label!="Play today's puzzle" or play_prefix(crop,bounds)
    return False


def start_button(image):
    from agent import component_boxes,label_shapes,locate_game_label
    matches=[]
    for box in button_interiors(image,component_boxes):
        if read_label(image.crop(box),locate_game_label,label_shapes):
            l,t,r,b=box
            matches.append(((l+r)/(2*image.width),(t+b)/(2*image.height)))
    return matches[0] if len(matches)==1 else None
