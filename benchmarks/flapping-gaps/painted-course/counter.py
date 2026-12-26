"""Read the outlined score from the original participant camera, outside the player."""
from io import BytesIO

import numpy as np
from PIL import Image, ImageFilter


def title_ink(picture):
    """Extract the large yellow title wordmark, separately from the white counter."""
    with Image.open(BytesIO(picture)) as img:
        w,h=img.size
        box=(w//2-round(.21*h),round(.196*h),w//2+round(.21*h),round(.282*h))
        data=np.asarray(img.crop(box).convert("RGB"),dtype=np.int16)
    r,g,b=np.rollaxis(data,2)
    return (r>185)&(g>135)&(b<110)&(r-b>100)


def digit(picture):
    with Image.open(BytesIO(picture)) as img:
        w, h = img.size
        l, t = w//2 - int(.08*h), int(.075*h)
        rgb = np.asarray(img.crop((l,t,w-l,int(.195*h))).convert("RGB"), dtype=np.int16)
    white = (rgb.min(axis=2) > 205) & (np.ptp(rgb, axis=2) < 42)
    dark = rgb.max(axis=2) < 100
    parts = []
    # The inner white ink is separated from sky and clouds by its own dark border.
    while white.any():
        y,x = map(int,np.argwhere(white)[0])
        stack=[(x,y)]
        white[y,x]=False
        coords=[]
        while stack:
            x,y=stack.pop()
            coords.append((x,y))
            for u,v in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if 0 <= u < white.shape[1] and 0 <= v < white.shape[0] and white[v,u]:
                    white[v,u]=False
                    stack.append((u,v))
        xs,ys=zip(*coords)
        left,right=min(xs),max(xs)+1
        top,bottom=min(ys),max(ys)+1
        width,height=right-left,bottom-top
        if not (.027*h < height < .073*h and .14 < width/height < 1.25):
            continue
        if min(left,top)<2 or right+2>white.shape[1] or bottom+2>white.shape[0]:
            continue
        ink=np.zeros((height+4,width+4),np.uint8)
        ink[np.asarray(ys)-top+2,np.asarray(xs)-left+2]=255
        im=Image.fromarray(ink)
        rim=(np.asarray(im.filter(ImageFilter.MaxFilter(5)))>0)&(ink==0)
        if dark[top-2:bottom+2,left-2:right+2][rim].mean() < .50:
            continue
        parts.append((left,right,im.crop((2,2,width+2,height+2)).resize((24,32),Image.Resampling.BOX)))
    if not parts:
        return None
    parts.sort(key=lambda p:p[0])
    if abs((parts[0][0]+parts[-1][1])/2+l-w/2) > .015*h or len(parts)>2:
        return None
    return [np.asarray(p[2])>127 for p in parts]


def identify(parts, templates):
    if parts is None:
        return None
    value=0
    for mask in parts:
        scores=sorted((((mask^seen).sum()/(mask|seen).sum()),n) for n,seen in templates.items())
        if scores[0][0] > .25 or (len(scores)>1 and scores[1][0]-scores[0][0]<.06):
            return None
        value=10*value+scores[0][1]
    return value
