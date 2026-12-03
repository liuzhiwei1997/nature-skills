#!/usr/bin/env python3
"""Reproduce three specific published STATISTICAL layouts with simulated data.

No published data/panels are reproduced. No new chart composition is proposed.
Every layout is pinned to a journal DOI, figure and subpanel in the source ledger.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR','/tmp/sci-source-layout')
os.environ.setdefault('XDG_CACHE_HOME','/tmp/sci-source-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.collections import PathCollection
from matplotlib.colors import ListedColormap
from matplotlib.font_manager import FontProperties, findfont
from matplotlib.text import Text
import numpy as np
import pandas as pd
from PIL import Image
from pypdf import PdfReader
from publication_examples import mean_ci
from literature_design import eligible_journal

ROOT=Path(__file__).resolve().parents[1]
SEED=20261203
try:
    findfont(FontProperties(family='Liberation Sans'),fallback_to_default=False)
    FONT='Liberation Sans'
except ValueError:
    FONT='DejaVu Sans'
RC={'font.family':FONT,'font.size':7,'axes.labelsize':7,'axes.titlesize':7,
    'xtick.labelsize':6.5,'ytick.labelsize':6.5,'axes.linewidth':.5,
    'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
    'pdf.fonttype':42,'svg.fonttype':'none','figure.facecolor':'white'}


def source(template):
    catalog=json.loads((ROOT/'references/source-layouts.json').read_text())
    item=next((x for x in catalog['templates'] if x['id']==template),None)
    if item is None:raise ValueError('No reviewed published source layout for this template.')
    if item.get('visually_reviewed') is not True or len(item.get('source_image_sha256','')) != 64:
        raise ValueError('A visually reviewed source image with recorded identity is required.')
    policy=json.loads((ROOT/'references/journal-policy.json').read_text())
    allowed={x['journal'] for x in policy['journals'] if eligible_journal(x)}
    if item['journal'] not in allowed:raise ValueError('Source journal does not meet the CAS gate.')
    if not any(x['doi']==item['doi'] and item['figure'] in x['figures'] for x in policy['articles']):
        raise ValueError('Source figure is not in the reviewed article ledger.')
    return item


def footer(fig,item):
    fig.text(.08,.027,f"SIMULATED DATA  |  Layout reference: {item['journal']}, Fig. {item['figure']}{item['panels']}",fontsize=5.6,color='#555555')


def finish(fig,out,name,item,caption,files):
    fig.canvas.draw();renderer=fig.canvas.get_renderer();clipped=[]
    for ax in fig.axes:
        if any(isinstance(x,PathCollection) for x in ax.collections):raise ValueError('Forbidden scatter overlay.')
    for t in fig.findobj(Text):
        if t.get_visible() and t.get_text().strip():
            b=t.get_window_extent(renderer)
            if b.x0 < -1 or b.y0 < -1 or b.x1 > fig.bbox.width+1 or b.y1 > fig.bbox.height+1:clipped.append(t.get_text())
    for ext in ['pdf','svg']:fig.savefig(out/f'{name}.{ext}',bbox_inches=None,facecolor='white')
    fig.savefig(out/f'{name}.png',dpi=400,bbox_inches=None,facecolor='white')
    fig.savefig(out/f'{name}-preview.png',dpi=180,bbox_inches=None,facecolor='white')
    with Image.open(out/f'{name}.png') as im:
        im.convert('RGB').save(out/f'{name}.tiff',compression='tiff_lzw',dpi=(400,400))
        im.convert('L').save(out/f'{name}-grayscale.png',dpi=(400,400))
    box=PdfReader(out/f'{name}.pdf').pages[0].mediabox
    report={'skill_version':'1.3.0','template':item,'simulated':True,'api_called':False,'seed':SEED,
            'pdf_size_mm':[float(box.width)*25.4/72,float(box.height)*25.4/72],
            'font':FONT,'font_note':'Sans-serif substitute; no claim of pixel-identical source typography.',
            'off_page_text':clipped,'scatter_overlays':0,'visual_review':'pending','journal_compliance':'pending_target_journal',
            'source_data_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
            'render_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/f'{name}-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (out/f'{name}-caption.txt').write_text(caption+'\n')
    plt.close(fig)
    if clipped:print('OFF PAGE',name,clipped,flush=True)
    return report


def clinical_bars(out):
    item=source('clinical-grouped-bars');rng=np.random.default_rng(SEED);rows=[]
    for group,p in [('Cohort A',.90),('Cohort B',.82)]:
        for i in range(40):
            acceptable=bool(rng.binomial(1,p));applicable=bool(rng.binomial(1,p+.04))
            selected=bool(rng.binomial(1,p-.05)) if applicable else None
            rows.append({'subject':group[-1]+f'{i:03}','group':group,'acceptable':acceptable,'applicable':applicable,'selected_if_applicable':selected})
    data=pd.DataFrame(rows);csv=out/'clinical-source-data.csv';data.to_csv(csv,index=False)
    fig=plt.figure(figsize=(183/25.4,83/25.4));fig.text(.025,.945,'a',weight='bold',fontsize=11)
    colors=['#00A2FF','#61D836','#929292'];summaries=[]
    for axis_id,rect,fields,labels in [(0,[.10,.26,.50,.57],['acceptable','applicable'],['Plan acceptable','Method applicable']),
                                        (1,[.735,.26,.225,.57],['selected_if_applicable'],['Plan selected from\napplicable cases'])]:
        ax=fig.add_axes(rect);width=.23
        for k,group in enumerate(['Cohort A','Cohort B','Overall']):
            sub=data if group=='Overall' else data[data.group==group];counts=[];vals=[]
            for field in fields:
                v=sub[field].dropna().astype(int);counts.append(len(v));vals.append(v.mean()*100)
                summaries.append({'panel':axis_id,'group':group,'endpoint':field,'events':int(v.sum()),'denominator':len(v),'percent':v.mean()*100})
            bars=ax.bar(np.arange(len(fields))+(k-1)*width,vals,width=width*.96,color=colors[k],edgecolor='none',zorder=3)
            for b,v in zip(bars,vals):ax.text(b.get_x()+b.get_width()/2,v+2,f'{v:.0f}',ha='center',fontsize=6)
        ax.set_ylim(0,110);ax.set_yticks([0,20,40,60,80,100]);ax.set_xticks(range(len(fields)),labels)
        ax.tick_params(length=0);ax.spines['left'].set_visible(False);ax.spines['bottom'].set_visible(False)
        ax.set_axisbelow(True);ax.yaxis.grid(True,color='#DDDDDD',lw=.4)
        if axis_id==0:ax.set_ylabel('Percentage of simulated cases')
        legend=[]
        for group,col in zip(['Cohort A','Cohort B','Overall'],colors):
            sub=data if group=='Overall' else data[data.group==group]
            legend.append(Patch(facecolor=col,label=f'{group} ($n$ = {sub[fields[0]].notna().sum()})'))
        ax.legend(handles=legend,loc='lower left',bbox_to_anchor=(-.02,1.01),fontsize=6,handlelength=1.0,handletextpad=.4,labelspacing=.2)
    footer(fig,item);summary=out/'clinical-percentages.csv';pd.DataFrame(summaries).to_csv(summary,index=False)
    return finish(fig,out,'01-source-grouped-bars',item,'SIMULATED labels, not clinical study results. Layout follows Nature Medicine 2021 Fig.3a: two side-by-side grouped-column panels, blue/green/grey groups, zero-based percent axes, numeric labels and group-n legends. First panel has two binary endpoints in the full 40+40=80 cohort; second uses only applicable cases, with its own denominator. Raw binary counts produce all percentages. No copied paper numbers, p values or efficacy claims. Minor differences: replacement endpoint/group labels, calculated sample sizes, square rather than rounded bar corners, substitute sans-serif font.',[csv,summary])


def quality_bars(out):
    item=source('imaging-quality-bars');rng=np.random.default_rng(SEED+1)
    groups=['2D pelvis','2D head','2D thorax\nand abdomen','3D head','CBCT'];methods=['Generating','Undersampling','Full sampling'];rows=[]
    probs=[[.01,.03,.10,.43,.43],[.05,.14,.43,.31,.07],[.00,.03,.13,.40,.44]]
    for cat in groups:
        for case in range(16):
            for method,p in zip(methods,probs):
                rows.append({'subject':cat.replace('\n',' ')+f'-{case:02}','category':cat,'method':method,
                             'quality':int(rng.choice(np.arange(1,6),p=p)),
                             'diagnostic':int(rng.choice(np.arange(1,6),p=p))})
    data=pd.DataFrame(rows);csv=out/'quality-subject-ratings.csv';data.to_csv(csv,index=False);summary=[]
    fig=plt.figure(figsize=(183/25.4,100/25.4));colors=['#67C2A3','#0080C0','#8EA0C9']
    for j,(metric,label) in enumerate([('quality','Score (overall video quality)'),('diagnostic','Score (diagnostic capacity)')]):
        ax=fig.add_axes([.14+j*.46,.24,.355,.60]);cats=['ALL']+groups
        for k,method in enumerate(methods):
            means=[];errors=[]
            for cat in cats:
                sub=data[(data.method==method)&((data.category==cat) if cat!='ALL' else True)];m,b=mean_ci(sub[metric],rng);means.append(m);errors.append([m-b[0],b[1]-m])
                summary.append({'metric':metric,'category':cat,'method':method,'subjects':len(sub),'mean':m,'ci_low':b[0],'ci_high':b[1]})
            ax.barh(np.arange(6)+(k-1)*.225,means,height=.19,color=colors[k],edgecolor='none',xerr=np.array(errors).T,error_kw={'elinewidth':.55,'capsize':1.2,'capthick':.55,'ecolor':'#5B666A'})
        ax.set(xlim=(0,5.5),ylim=(5.6,-.6),xlabel=label);ax.set_xticks([0,1,2,3,4,5]);ax.set_yticks(range(6),cats);ax.tick_params(length=2,width=.5)
        ax.annotate(chr(97+j),(-.30,1.045),xycoords='axes fraction',fontsize=11,weight='bold')
    fig.legend(handles=[Patch(facecolor=c,label=m) for c,m in zip(colors,methods)],loc='lower center',bbox_to_anchor=(.55,.105),ncol=3,fontsize=6.8,frameon=False,columnspacing=1.6)
    footer(fig,item);f=out/'quality-means-and-ci.csv';pd.DataFrame(summary).to_csv(f,index=False)
    return finish(fig,out,'02-source-horizontal-bars',item,'SIMULATED ordinal 1–5 ratings, not real image/model assessments. Layout follows Nature Medicine 2026 Fig.3a–b: two horizontal grouped-bar panels, same row order, three methods, original mint/blue/periwinkle fill colors, 0–5 score ticks and lower shared legend. Bar-attached whiskers follow the source visual form; no dots or point-interval plots. Intervals are recomputed as 95% percentile bootstrap CIs (2,000 independent-subject resamples), not copied or assumed to be the paper\'s original interval definition. Each modality has 16 independent simulated cases rated once per method; ALL combines 80 cases per method. No p values. Differences: substitute sans-serif font, replacement values and explicit interval method.',[csv,f])


def confusion(out):
    item=source('binary-confusion-panels');rng=np.random.default_rng(SEED+2);rows=[];summaries=[]
    fig=plt.figure(figsize=(183/25.4,92/25.4))
    palettes=[['#F1EEF6','#7A72B0','#B5A4CF','#4E467D'],['#EEF5EA','#49A460','#B8DDB4','#398C4C']]
    for j,cohort in enumerate(['Evaluation A','Evaluation B']):
        actual=rng.choice([2,1],200);correct=rng.random(200)<[.58,.63][j];pred=np.where(correct,actual,3-actual)
        mat=np.array([[np.sum((pred==p)&(actual==a)) for a in [2,1]] for p in [2,1]]);pct=mat/len(actual)*100
        for i,(a,p) in enumerate(zip(actual,pred)):rows.append({'subject':f'{cohort[-1]}-{i:03}','cohort':cohort,'actual_class':int(a),'predicted_class':int(p)})
        ax=fig.add_axes([.14+j*.48,.25,.295,.60]);ax.imshow([[0,1],[2,3]],cmap=ListedColormap(palettes[j]),vmin=0,vmax=3,interpolation='nearest')
        for r in range(2):
            for c in range(2):
                ax.text(c,r,f'{pct[r,c]:.1f}%',ha='center',va='center',fontsize=7,color='white' if r==c==1 else '#222222')
                summaries.append({'cohort':cohort,'predicted':[2,1][r],'actual':[2,1][c],'n':int(mat[r,c]),'joint_percent':pct[r,c]})
        ax.set_xticks([0,1],['2','1']);ax.xaxis.tick_top();ax.set_yticks([0,1],['2','1']);ax.tick_params(length=0,pad=6)
        ax.set_ylabel('Prediction',labelpad=10);ax.set_title('Actual',pad=21);ax.spines[:].set_visible(False)
        ax.annotate(chr(99+j),(-.35,1.16),xycoords='axes fraction',fontsize=11,weight='bold')
        for k,value in enumerate(pct.sum(axis=0)):ax.text(k,1.73,f'{value:.1f}%',ha='center',fontsize=6.3,clip_on=False)
        for k,value in enumerate(pct.sum(axis=1)):ax.text(1.76,k,f'{value:.1f}%',va='center',rotation=90,fontsize=6.3,clip_on=False)
        ax.text(.5,-.24,cohort+' · n = 200',transform=ax.transAxes,ha='center',fontsize=7)
    footer(fig,item);csv=out/'confusion-subject-data.csv';pd.DataFrame(rows).to_csv(csv,index=False);f=out/'confusion-counts.csv';pd.DataFrame(summaries).to_csv(f,index=False)
    return finish(fig,out,'03-source-confusion-matrices',item,'SIMULATED binary decisions. Layout follows Nature Medicine 2026 Fig.3c–d: two four-cell matrices, purple and green categorical cell shades, Actual above, Prediction left, class order 2/1 and printed marginal totals. Cell labels are joint percentages of all 200 simulated cases per evaluation, NOT row-normalized rates; each matrix sums to 100%. Shading identifies the four joint outcomes as in the reference, and is not a continuous accuracy scale. No original paper counts or conclusions copied. Differences: replacement evaluation labels/values, plain marginal labels rather than source marginal strips, substitute sans-serif font. Source raw data permit all counts to be recomputed.',[csv,f])


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out)
    if out.exists() and any(out.iterdir()):p.error('Choose a new or empty directory.')
    out.mkdir(parents=True,exist_ok=True)
    with plt.rc_context(RC):r={'clinical':clinical_bars(out),'quality':quality_bars(out),'confusion':confusion(out)}
    (out/'source-layout-report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:{'source':v['template']['doi']+' Fig'+v['template']['figure']+v['template']['panels'],'off_page_text':v['off_page_text']} for k,v in r.items()}),flush=True)


if __name__=='__main__':main()
