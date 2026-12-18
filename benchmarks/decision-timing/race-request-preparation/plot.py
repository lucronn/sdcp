"""Plot every preparation measurement from the four paired live races."""
import gzip
import json
from pathlib import Path
from statistics import median
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

root=Path(__file__).resolve().parent
fig,axes=plt.subplots(1,2,figsize=(10.2,4.35),sharey=True)
colors={'stock':'#345779','reuse':'#b75020'}
labels={'stock':'Stock','reuse':'Catalog reuse'}
for ax,host,title in zip(axes,('mac','linux'),('Mac','Linux VM')):
    for mode in ('stock','reuse'):
        rows=json.loads(gzip.decompress((root/f'{host}-{mode}.json.gz').read_bytes()))['rows']
        seconds=[r['seconds'] for r in rows]
        ms=[r['cpu_ns']/1e6 for r in rows]
        ax.scatter(seconds,ms,s=9,alpha=.69,color=colors[mode],marker='o' if mode=='stock' else '^',
                   linewidths=0,label=labels[mode])
        ax.axhline(median(ms),color=colors[mode],linewidth=1.15,alpha=.8)
        if host=='linux' and mode=='stock':
            i=ms.index(max(ms))
            ax.annotate(f'{ms[i]:.1f} ms',(seconds[i],ms[i]),xytext=(0,-14),
                        textcoords='offset points',ha='center',fontsize=8,color=colors[mode])
    ax.set(title=title,xlabel='Game time (seconds)',xlim=(-.6,30.6),ylim=(.2,130),yscale='log')
    ax.set_xticks([0,10,20,30])
    ax.yaxis.set_major_locator(FixedLocator([.25,.5,1,2,5,10,30,100]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x:g}'))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.grid(axis='y',alpha=.17)
    ax.spines[['top','right']].set_visible(False)
axes[0].set_ylabel('Gateway preparation CPU (ms, log scale)')
fig.suptitle('Preparing 149 requests per race',fontsize=16,fontweight='bold',x=.08,ha='left')
fig.legend(*axes[0].get_legend_handles_labels(),loc='upper right',bbox_to_anchor=(.97,.99),
           ncols=2,frameon=False)
fig.text(.08,.022,'Each point is a delivered request. Horizontal lines show the medians.',fontsize=9)
fig.subplots_adjust(top=.80,bottom=.19,left=.08,right=.98,wspace=.08)
fig.savefig(root/'preparation.png',dpi=155,facecolor='white')
