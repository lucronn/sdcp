"""Plot complete decision CPU on the same four original cameras."""
import json
from pathlib import Path
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
PAPER="#faf9f2"
FG="#18362c"
GREY="#75817c"
GREEN="#216e55"


def render():
    mac=json.loads((HERE/"mac-timing.json").read_bytes())["courses"]
    mac["september"]=json.loads((HERE/"september-timing.json").read_bytes())
    with ZipFile(HERE/"ubuntu.zip") as archive:
        linux=json.loads(archive.read("timing.json"))["courses"]
    fig,axes=plt.subplots(1,2,figsize=(11.8,5.7))
    fig.patch.set_facecolor(PAPER)
    fig.subplots_adjust(left=.10,bottom=.24,right=.96,top=.75,wspace=.40)
    fig.text(.035,.925,"How much CPU did the same move take?",size=21,color=FG,weight="bold")
    fig.text(.036,.855,"Complete player decision, in milliseconds per turn",size=13,color=GREY)
    for ax,(host,rows) in zip(axes,(("Mac",mac),("Ubuntu",linux)),strict=True):
        ax.set_facecolor(PAPER);ax.set_title(host,loc="left",fontsize=15,fontweight="bold",color=FG)
        ax.set_axisbelow(True);ax.grid(axis="x",alpha=.11)
        ax.spines[["left","right","top"]].set_visible(False);ax.spines["bottom"].set_color("#b7c3ba")
        ax.tick_params(axis="y",length=0,pad=8,colors=FG);ax.tick_params(axis="x",colors=GREY)
        courses=["january","february","march","september"];ax.set_yticks(range(4),[s.title() for s in courses])
        ax.set_ylim(3.5,-.5);ax.set_xlim(0,15)
        for i,course in enumerate(courses):
            if course not in rows:
                ax.text(.25,i,"No Ubuntu timing on this camera",color=GREY,va="center",fontsize=9)
                continue
            r=rows[course];a,b=[r[role]["total_ms"]/449 for role in ("previous","candidate")]
            ax.plot([b,a],[i,i],color="#afbeb3",linewidth=4,solid_capstyle="round")
            ax.scatter(a,i,facecolor=PAPER,edgecolor=GREY,linewidths=2,s=64,zorder=3)
            ax.scatter(b,i,color=GREEN,s=64,zorder=3)
            ax.text(a+.4,i,f"{a:.1f} → {b:.1f}",va="center",fontsize=9,color=FG)
    fig.text(.035,.105,"○  Original player     ●  Revised player",color=FG,size=12)
    fig.text(.035,.049,"449 original moves per course. Median total CPU across four alternating pairs, divided by 449.",color=GREY,size=10)
    fig.savefig(HERE/"decision-cpu.png",dpi=150,facecolor=PAPER)
    plt.close(fig)


if __name__=="__main__":
    render()
