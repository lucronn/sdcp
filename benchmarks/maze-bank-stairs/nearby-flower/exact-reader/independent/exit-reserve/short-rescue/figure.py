"""Plot the original junction pixels and the three measured peaks on each date."""
from io import BytesIO
import json
from math import ceil
from pathlib import Path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import StrMethodFormatter
from PIL import Image

HERE = Path(__file__).resolve().parent
DIRECTIONS = {"ArrowUp":(0,-1), "ArrowDown":(0,1), "ArrowLeft":(-1,0), "ArrowRight":(1,0)}


def jpeg_crop(archive, probe):
    with tarfile.open(archive) as tape:
        original = tape.extractfile("junction/" + probe["picture"] + ".jpg").read()
    with Image.open(BytesIO(original)) as picture:
        width,height = picture.size
        tile = min(height / 22, width / 30)
        x0,y0 = (width - 30 * tile) / 2,(height - 20 * tile) / 2
        player = probe["initial"]["player"]
        x,y = player % 30, player // 30
        left = max(0,min(30-11,x-5))
        top = max(0,min(20-7,y-3))
        bounds = tuple(round(v) for v in (x0+left*tile,y0+top*tile,x0+(left+11)*tile,y0+(top+7)*tile))
        return picture.crop(bounds).convert("RGB"), (x-left+.5,y-top+.5)


def draw():
    reports = {tag:json.loads((HERE/(tag+".json")).read_bytes()) for tag in ("november","july")}
    maxima = [r["result"]["peak"]["score"] for r in reports.values()]
    maxima.extend(v["peak"]["score"] for r in reports.values() for v in r["controls"].values())
    limit = 1000 * ceil(1.13 * max(maxima) / 1000)
    fig, axes = plt.subplots(2,2,figsize=(9.6,5.9),gridspec_kw={"height_ratios":[1.4,1]})
    fig.subplots_adjust(left=.14,right=.95,top=.84,bottom=.12,wspace=.52,hspace=.52)
    fig.suptitle("When the maze player spends its last few moves",x=.05,y=.97,ha="left",fontsize=17)
    for col,(label,date) in enumerate((("november","November 11"),("july","July 23"))):
        report=reports[label]
        probe=report["junctions"][-1]
        image,(x,y)=jpeg_crop(HERE/(label+".tar.xz"),probe)
        ax=axes[0,col]
        ax.imshow(image,extent=(0,11,7,0))
        if probe["acknowledged"] and probe["actual"] in DIRECTIONS:
            dx,dy=DIRECTIONS[probe["actual"]]
            ax.annotate("",xy=(x+1.12*dx,y+1.12*dy),xytext=(x+.3*dx,y+.3*dy),
                        arrowprops=dict(arrowstyle="->",color="#ffffff",lw=2))
        ax.set_axis_off()
        ax.set_title(f'{date}  ·  Floor {probe["initial"]["floor"]}',loc="left",fontsize=13)
        result=report["result"]["peak"]["score"]
        control=report["controls"]
        other="three_move" if label=="november" else "earlier_best"
        scores=[control["installed"]["peak"]["score"], control[other]["peak"]["score"],result]
        names=["Installed","Three-move trial" if label=="november" else "Earlier July best","New player"]
        ax=axes[1,col]
        bars=ax.barh(names,scores,color=["#a4afb6","#687888","#137568"],height=.56)
        ax.invert_yaxis()
        ax.set_axisbelow(True)
        ax.set_xlim(0,limit)
        ax.set_xticks(range(0,limit,2000))
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.set_xlabel("Peak score in ten game minutes",size=9)
        ax.grid(axis="x",alpha=.17)
        ax.spines[["top","right","left"]].set_visible(False)
        ax.tick_params(axis="y",length=0,labelsize=9)
        ax.bar_label(bars,labels=[f"{n:,}" for n in scores],padding=3,fontsize=9)
    fig.savefig(HERE/"two-boards.png",dpi=165,facecolor="white")
    plt.close(fig)
    draw_pickup_message(reports["july"])


def draw_pickup_message(report):
    difference = report["junctions"][0]["terrain_differences"][0]
    before,after = map(int,difference["flanking_pictures"])
    tile = difference["tile"]
    fig,axes = plt.subplots(3,1,figsize=(7.2,3.8))
    fig.subplots_adjust(left=.15,right=.98,top=.86,bottom=.03,hspace=.25)
    fig.suptitle("A pickup message covers one floor tile",x=.03,ha="left",fontsize=15)
    with tarfile.open(HERE/"july.tar.xz") as tape:
        index = {r["frame"]:r["sha256"] for r in map(json.loads,tape.extractfile("junction.jsonl"))}
        for ax,f,label in zip(axes,(before,difference["frame"],after),("Before","Pickup","After"),strict=True):
            jpeg=tape.extractfile("junction/"+index[f]+".jpg").read()
            with Image.open(BytesIO(jpeg)) as image:
                w,h=image.size
                size=min(h/22,w/30)
                x=(w-30*size)/2+(tile%30)*size
                y=(h-20*size)/2+(tile//30)*size
                top=round(y-.35*size)
                crop=image.crop((0,top,round(x+7*size),round(y+1.35*size)))
            ax.imshow(crop)
            ax.add_patch(Rectangle((x,y-top),size,size,fill=False,edgecolor="#ffa934",linewidth=1.1))
            ax.text(-.018,.5,f"{label}\n{f/20:.1f} s",transform=ax.transAxes,ha="right",va="center",fontsize=9)
            ax.set_axis_off()
    fig.savefig(HERE/"pickup-message.png",dpi=150,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    draw()
