"""Plot the difference between the two best pictured scores through the full race."""
import argparse
import gzip
import json
from pathlib import Path
import sys


def peaks(folder):
    from race_score import RaceScores
    reader = RaceScores()
    points = []
    with gzip.open(folder/'turns.jsonl.gz','rt') as src:
        for row in map(json.loads,src):
            reader.observe(row['frame'],row['race_screen'],row['race_score'])
            points.append((row['seconds'],reader.peak['score'] if reader.peak else None))
    return points


def render(races, bench, image):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt

    sys.path.insert(0,str(bench/'four-games'))
    left,right = peaks(races/'base'),peaks(races/'variant')
    assert len(left)==len(right)==2999 and all(a[0]==b[0] for a,b in zip(left,right))
    series=[(a[0]/60,b[1]-a[1]) for a,b in zip(left,right) if a[1] is not None and b[1] is not None]
    x,y=zip(*series)
    fig,ax=plt.subplots(figsize=(9,4.6),layout='constrained',facecolor='white')
    ax.set_title('Full-health trial’s lead over the original driver',loc='left',pad=21,fontsize=16,weight='bold')
    ax.axhline(0,color='#52616b',linewidth=1)
    ax.axvline(2,color='#a3afb6',linestyle='--',linewidth=1)
    ax.text(2.06,.96,'Two-minute check',transform=ax.get_xaxis_transform(),va='top',color='#4d5b63',fontsize=9)
    ax.step(x,y,where='post',linewidth=1.5,color='#195a79')
    ax.fill_between(x,0,y,step='post',color='#348296',alpha=.13)
    ax.scatter([x[-1]],[y[-1]],s=26,zorder=3,color='#195a79')
    ax.annotate(f'{y[-1]:+d}',(x[-1],y[-1]),xytext=(5,0),textcoords='offset points',va='center',
                fontsize=10,color='#17364a',weight='bold')
    ax.set_xlim(0,10.65)
    ax.set_xticks(range(11))
    ax.set_xlabel('Game time (minutes)')
    ax.set_ylabel('Difference in best confirmed HUD score (points)')
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.15)
    fig.savefig(image,dpi=150)
    plt.close(fig)
    print(f'{len(series)} matched observations, final original {left[-1][1]}, trial {right[-1][1]}')


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    for k in ('races','benchmarks','image'):
        arg.add_argument(k,type=Path)
    a=arg.parse_args()
    render(a.races,a.benchmarks.resolve(),a.image)
