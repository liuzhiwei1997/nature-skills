#!/usr/bin/env python3
"""Owner-approved alternatives: no data points, connecting lines, or error bars.

Replot the SAME explicitly simulated data from the rejected gallery, with
matrices, filled distributions, numerical intervals and state flows.
"""
import argparse
import json
import os
from pathlib import Path
import hashlib
os.environ.setdefault('MPLCONFIGDIR','/tmp/sci-review-mpl')
os.environ.setdefault('XDG_CACHE_HOME','/tmp/sci-review-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
from matplotlib.patches import Patch, Rectangle, PathPatch
from matplotlib.path import Path as MPath
from matplotlib.collections import PathCollection
from matplotlib.text import Text
import numpy as np
import pandas as pd
from PIL import Image
from pypdf import PdfReader
from publication_examples import mean_ci

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'examples/review-data'
SEED=20261203
TEAL,GRAY,INK='#147E87','#9CA4AB','#27343D'
GRADE=['#EDE8DC','#E6CBA0','#CF9D57','#B36942','#7B3D4D','#BBC5CF']
RC={'font.family':'DejaVu Sans','font.size':7.2,'axes.labelsize':7.2,
    'axes.titlesize':8.2,'xtick.labelsize':6.8,'ytick.labelsize':6.8,
    'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.6,
    'pdf.fonttype':42,'svg.fonttype':'none','text.color':INK,
    'axes.labelcolor':INK,'axes.edgecolor':'#727D85','figure.facecolor':'white'}


def density(values,grid,bounded=False):
    """Scott Gaussian KDE; reflect at 0/1 for Dice, normalize on shown grid."""
    v=np.asarray(values,dtype=float);bw=max(np.std(v,ddof=1)*len(v)**(-.2),1e-4)
    def kernel(means):return np.exp(-.5*((grid[:,None]-means[None,:])/bw)**2).mean(axis=1)/(bw*np.sqrt(2*np.pi))
    d=kernel(v)
    if bounded:d+=kernel(-v)+kernel(2-v)
    return d/np.trapezoid(d,grid)


def title(fig,text,n):
    fig.text(.075,.973,text,fontsize=9.1,va='top',weight='medium')
    fig.text(.975,.973,n,fontsize=6.5,va='top',ha='right',color='#59666F')


def panel(ax,letter,text):
    ax.set_title(text,loc='left',pad=12,fontsize=8)
    ax.annotate(letter,(-.018,1),xycoords='axes fraction',xytext=(0,12),textcoords='offset points',ha='right',va='baseline',fontsize=11,weight='bold')


def foot(fig,text):
    fig.text(.075,.032,'SIMULATED DATA',fontsize=6.2,weight='bold',color='#59666F')
    fig.text(.075,.014,text,fontsize=6,color='#59666F')


def finish(fig,out,name,caption,sources,refs):
    # Artist-level gate: no scatter collections, error bars, or plotted data lines.
    for ax in fig.axes:
        if any(isinstance(c,PathCollection) for c in ax.collections):raise ValueError('Forbidden scatter artist')
        if ax.lines:raise ValueError('Data/reference line artist is forbidden in this gallery')
    fig.canvas.draw();renderer=fig.canvas.get_renderer();clipped=[]
    for t in fig.findobj(Text):
        if t.get_visible() and t.get_text().strip():
            b=t.get_window_extent(renderer)
            if b.x0 < -1 or b.y0 < -1 or b.x1 > fig.bbox.width+1 or b.y1 > fig.bbox.height+1:clipped.append(t.get_text())
    for ext in ['pdf','svg']:
        fig.savefig(out/f'{name}.{ext}',bbox_inches=None,facecolor='white')
    fig.savefig(out/f'{name}.png',dpi=400,bbox_inches=None,facecolor='white')
    fig.savefig(out/f'{name}-preview.png',dpi=180,bbox_inches=None,facecolor='white')
    with Image.open(out/f'{name}.png') as im:
        im.convert('RGB').save(out/f'{name}.tiff',compression='tiff_lzw',dpi=(400,400))
        im.convert('L').save(out/f'{name}-grayscale.png',dpi=(400,400))
        pixels=im.size
    box=PdfReader(out/f'{name}.pdf').pages[0].mediabox
    report={'skill_version':'1.2.0','seed':SEED,'simulated':True,'api_called':False,
            'point_line_artist_count':0,'off_page_text':clipped,'pdf_size_mm':[float(box.width)*25.4/72,float(box.height)*25.4/72],
            'png_pixels':pixels,'dpi':400,'visual_review':'pending','journal_compliance':'pending_target_journal',
            'sources':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'references':refs}
    (out/f'{name}-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (out/f'{name}-caption.txt').write_text(caption+'\n')
    plt.close(fig)
    if clipped:print('OFF PAGE',name,clipped,flush=True)
    return report


def imaging(out):
    source=DATA/'02-segmentation-subject-organ.csv';data=pd.read_csv(source)
    sites=['Internal','External A','External B'];organs=data.organ.drop_duplicates().tolist()
    patient=data.groupby(['site','subject'],sort=False).mean(numeric_only=True).reset_index()
    ids=[s for site in sites for s in patient.loc[patient.site==site,'subject']]
    delta=data.assign(delta=data.candidate_dice-data.reference_dice).pivot(index='organ',columns='subject',values='delta').reindex(index=organs,columns=ids)
    fig=plt.figure(figsize=(183/25.4,164/25.4));title(fig,'Segmentation: case structure and transfer','152 simulated subjects · 8 structures')
    ax=fig.add_axes([.16,.655,.805,.205]);bound=np.ceil(np.abs(delta.to_numpy()).max()/.02)*.02
    cmap=LinearSegmentedColormap.from_list('transfer',['#B57256','#FCFBF7',TEAL])
    im=ax.imshow(delta,aspect='auto',interpolation='nearest',cmap=cmap,norm=TwoSlopeNorm(vmin=-bound,vcenter=0,vmax=bound))
    ax.set_yticks(range(8),organs);ax.set_xticks([]);ax.tick_params(length=0);ax.spines[:].set_visible(False)
    panel(ax,'a','Paired ΔDice for every subject and structure')
    offset=0
    for site,n in zip(sites,[64,48,40]):
        ax.text((offset+n/2)/152,1.01,f'{site} · n = {n}',transform=ax.transAxes,ha='center',fontsize=6.5)
        if offset:ax.add_patch(Rectangle((offset-.5,-.5),.65,8,facecolor='white',lw=0))
        offset+=n
    cax=fig.add_axes([.66,.598,.305,.012]);cb=fig.colorbar(im,cax=cax,orientation='horizontal',ticks=[-bound,0,bound]);cb.outline.set_visible(False);cb.ax.tick_params(length=0,pad=2,labelsize=6)
    fig.text(.16,.602,'Columns: subject ID order within site',fontsize=6.2,color='#59666F')
    estimates=[];rng=np.random.default_rng(SEED)
    for xx,field,label,grid,bounded,letter in [(.16,'dice','Dice coefficient',np.linspace(.60,1,350),True,'b'),(.635,'hd95_mm','HD95 (mm)',np.linspace(0,16,350),False,'c')]:
        ax=fig.add_axes([xx,.265,.33,.25]);curves=[]
        for site in sites:
            sub=patient[patient.site==site]
            curves.append([density(sub[m+'_'+field],grid,bounded) for m in ['reference','candidate']])
            m,b=mean_ci(sub['candidate_'+field]-sub['reference_'+field],rng)
            estimates.append({'site':site,'metric':field,'mean':m,'low':b[0],'high':b[1]})
        peak=max(d.max() for pair in curves for d in pair)
        for j,(site,pair) in enumerate(zip(sites,curves)):
            ax.fill_between(grid,j,j-pair[0]/peak*.36,color=GRAY,alpha=.65,lw=0)
            ax.fill_between(grid,j,j+pair[1]/peak*.36,color=TEAL,alpha=.88,lw=0)
        ax.set(xlim=(grid[0],grid[-1]),ylim=(2.6,-.6),xlabel=label)
        ax.set_yticks(range(3),['Internal','Ext. A','Ext. B']);ax.tick_params(axis='y',length=0,pad=6);ax.spines['left'].set_visible(False)
        panel(ax,letter,'Case-level distributions' if letter=='b' else 'Boundary-error distributions')
        ax.set_xticks([.6,.7,.8,.9,1] if bounded else [0,4,8,12,16])
    fig.legend(handles=[Patch(facecolor=GRAY,label='Reference (upper half)'),Patch(facecolor=TEAL,label='Candidate (lower half)')],loc='upper center',bbox_to_anchor=(.54,.215),ncol=2,frameon=False,fontsize=6.6)
    fig.text(.075,.147,'Mean paired change [95% CI]',fontsize=6.3,weight='medium')
    for i,site in enumerate(sites):fig.text([.39,.63,.86][i],.147,site,ha='center',fontsize=6.5,weight='medium')
    for metric,y,lab in [('dice',.116,'ΔDice'),('hd95_mm',.083,'ΔHD95 (mm)')]:
        fig.text(.075,y,lab,fontsize=6.5)
        for i,site in enumerate(sites):
            e=next(x for x in estimates if x['site']==site and x['metric']==metric)
            s=f"{e['mean']:+.3f} [{e['low']:+.3f}, {e['high']:+.3f}]" if metric=='dice' else f"{e['mean']:+.2f} [{e['low']:+.2f}, {e['high']:+.2f}]"
            fig.text([.39,.63,.86][i],y,s,ha='center',fontsize=6.2)
    foot(fig,'Matrix retains all paired differences  |  Filled KDEs; no dots or whiskers  |  CIs resample independent subjects')
    pd.DataFrame(estimates).to_csv(out/'imaging-intervals.csv',index=False)
    return finish(fig,out,'01-imaging-matrix-density','SIMULATED metrics, same source data as the rejected point/line version. A: candidate minus reference Dice per subject/structure; all 152 subjects retained in ID order within site, no clustering or outcome selection. Symmetric color limits enclose every value. B–C: per-subject metrics averaged across eight structures. Filled Scott Gaussian KDEs, equal density scale within each panel, not sample-size areas; Dice KDE reflected at 0/1. Upper grey is reference, lower teal candidate. Table: mean paired differences and pointwise 95% percentile CIs from 2,000 subject resamples; no p values or multiplicity-adjusted claims. Source data remain available.',[source],['10.1038/s41467-026-78732-1 Fig3/Fig4: anatomy hierarchy and distinct evidence levels; owner preference overrides point/line encodings.'])


def plans(out):
    source=DATA/'01-plan-subjects.csv';archive=DATA/'01-subject-dvh.npz';data=pd.read_csv(source);arr=np.load(archive);grid=arr['dose_gy'];rng=np.random.default_rng(SEED)
    fig=plt.figure(figsize=(183/25.4,145/25.4));title(fig,'Radiotherapy: population envelopes and paired changes','72 independent simulated subjects')
    for j,organ in enumerate(['Target','Rectum','Bladder']):
        ax=fig.add_axes([.10+j*.315,.59,.245,.275])
        for method,col in [('reference',GRAY),('candidate',TEAL)]:
            q=np.quantile(arr[organ+'_'+method],[.25,.75],axis=0)
            ax.fill_between(grid,q[0],q[1],color=col,alpha=.45,lw=0)
        ax.set(xlim=(0,85),ylim=(0,103),xlabel='Dose (Gy)');ax.set_xticks([0,20,40,60,80]);ax.set_yticks([0,50,100])
        if j==0:ax.set_ylabel('Volume (%)')
        panel(ax,chr(97+j),organ+' · central 50%')
    fig.legend(handles=[Patch(facecolor=GRAY,alpha=.45,label='Reference IQR'),Patch(facecolor=TEAL,alpha=.45,label='Candidate IQR')],loc='upper center',bbox_to_anchor=(.53,.515),ncol=2,frameon=False,fontsize=6.8)
    ax=fig.add_axes([.19,.17,.395,.265]);dosegrid=np.linspace(-12,7,500);ds=[];est=[]
    organs=['Rectum','Bladder','Femoral heads','Target']
    for organ in organs:
        delta=data[organ+'_candidate_gy']-data[organ+'_reference_gy'];ds.append(density(delta,dosegrid));m,b=mean_ci(delta,rng);est.append({'organ':organ,'mean':m,'low':b[0],'high':b[1]})
    peak=max(v.max() for v in ds)
    for i,d in enumerate(ds):ax.fill_between(dosegrid,i-d/peak*.34,i+d/peak*.34,color=TEAL,alpha=.80,lw=0)
    ax.set(xlim=(-12,7),ylim=(3.6,-.6),xlabel='Candidate − reference (Gy)')
    ax.set_yticks(range(4),['Rectum $D_{mean}$','Bladder $D_{mean}$','Femoral $D_{mean}$','Target $D_{95}$']);ax.set_xticks([-10,-5,0,5]);ax.tick_params(axis='y',length=0);ax.spines['left'].set_visible(False)
    panel(ax,'d','Distribution of paired changes')
    ax=fig.add_axes([.69,.17,.275,.265]);ax.set_axis_off();panel(ax,'e','Mean [95% CI], Gy')
    for i,e in enumerate(est):ax.text(.05,1-(i+.6)/4.2,f"{e['mean']:+.2f}  [{e['low']:+.2f}, {e['high']:+.2f}]",fontsize=8,transform=ax.transAxes,va='center')
    ax.text(.05,-.08,'2,000 paired-subject resamples',fontsize=6.1,transform=ax.transAxes,color='#59666F')
    foot(fig,'Areas show variation, not a fitted treatment effect  |  Uncertainty stays in a numerical table  |  No clinical claims')
    pd.DataFrame(est).to_csv(out/'plan-intervals.csv',index=False)
    return finish(fig,out,'02-dose-envelopes-density','SIMULATED DATA, same paired dose data as the rejected gallery. A–C: only 25th–75th percentile DVH envelopes are shown; no median curve or fitted treatment effect. Both plans use identical axes. D: Scott Gaussian KDEs of all 72 subject-level paired differences, normalized on displayed grid with common density scale; no points or whiskers. E: actual mean changes and pointwise 95% paired-subject percentile bootstrap CIs (2,000 resamples). Dmean integrates each simulated DVH over 0–85 Gy; D95 interpolates that same curve. No superiority, p value or clinical threshold is claimed.',[source,archive],['10.1038/s41591-021-01359-w Fig4: connect individual/case evidence to cohort variability; original area/density adaptation.'])


def flow(ax,states):
    counts=np.array([np.bincount(states[:,k],minlength=6) for k in range(4)])
    unit=.80/len(states);gap=.026;positions={}
    for k in range(4):
        y=1.
        for s in range(6):
            h=counts[k,s]*unit;positions[k,s]=(y-h,y);y-=h+gap
    for k in range(3):
        trans=np.zeros((6,6),int)
        for a,b in zip(states[:,k],states[:,k+1]):trans[a,b]+=1
        used_out=np.zeros(6);used_in=np.zeros(6)
        for a in range(6):
            for b in range(6):
                n=trans[a,b]
                if not n:continue
                h=n*unit;y0=positions[k,a][0]+used_out[a];y1=positions[k+1,b][0]+used_in[b]
                used_out[a]+=h;used_in[b]+=h;x0=k+.035;x1=k+1-.035
                verts=[(x0,y0),(x0+.4,y0),(x1-.4,y1),(x1,y1),(x1,y1+h),(x1-.4,y1+h),(x0+.4,y0+h),(x0,y0+h),(x0,y0)]
                codes=[MPath.MOVETO,MPath.CURVE4,MPath.CURVE4,MPath.CURVE4,MPath.LINETO,MPath.CURVE4,MPath.CURVE4,MPath.CURVE4,MPath.CLOSEPOLY]
                ax.add_patch(PathPatch(MPath(verts,codes),facecolor=GRADE[a],edgecolor='none',alpha=.70))
        assert (trans.sum(axis=1)==counts[k]).all() and (trans.sum(axis=0)==counts[k+1]).all()
    for k in range(4):
        for s in range(6):
            low,high=positions[k,s]
            if high>low:ax.add_patch(Rectangle((k-.035,low),.07,high-low,facecolor=GRADE[s],edgecolor='none'))
    ax.set(xlim=(-.11,3.11),ylim=(-.07,1.02));ax.set_xticks(range(4),['Week 0','Week 3','Week 6','Week 10']);ax.set_yticks([]);ax.tick_params(axis='x',length=0,labelsize=6.6);ax.spines[:].set_visible(False)
    return counts


def toxicity(out):
    source=DATA/'03-toxicity-longitudinal.csv';data=pd.read_csv(source);groups=['Reference','Candidate'];weeks=[0,3,6,10];tables=[]
    fig=plt.figure(figsize=(183/25.4,158/25.4));title(fig,'Toxicity: state transitions and full-cohort composition','96 simulated subjects · missing visits retained')
    for j,group in enumerate(groups):
        wide=data[data.group==group].pivot(index='subject',columns='week',values='grade').reindex(columns=range(11));values=np.where(wide.notna(),wide,5).astype(int)
        ax=fig.add_axes([.075+j*.49,.50,.405,.345]);counts=flow(ax,values[:,weeks]);panel(ax,chr(97+j),f'{group} · all 48 subjects')
        for k,w in enumerate(weeks):
            for s in range(6):tables.append({'group':group,'week':w,'state':str(s) if s<5 else 'Missing','subjects':int(counts[k,s])})
    ax=fig.add_axes([.105,.19,.865,.205]);panel(ax,'c','Weekly composition · denominator fixed at 48 per group')
    for j,group in enumerate(groups):
        sub=data[data.group==group];counts=np.array([[np.count_nonzero((sub[sub.week==w].grade.fillna(5).astype(int)).to_numpy()==s) for w in range(11)] for s in range(6)])
        assert (counts.sum(axis=0)==48).all();bottom=np.zeros(11)
        for s in range(6):
            ax.bar(np.arange(11)+(j-.5)*.36,counts[s]/48*100,width=.32,bottom=bottom,color=GRADE[s],edgecolor='none',lw=0)
            bottom+=counts[s]/48*100
        for w in range(11):ax.text(w+(j-.5)*.36,-.10,'R' if j==0 else 'C',transform=ax.get_xaxis_transform(),ha='center',fontsize=5.7,color='#59666F')
    ax.set(xlim=(-.6,10.6),ylim=(0,100),ylabel='Full cohort (%)',xlabel='Week  ·  R = reference, C = candidate')
    ax.set_xticks(range(11));ax.tick_params(axis='x',pad=15,length=0);ax.set_yticks([0,50,100])
    fig.legend(handles=[Patch(facecolor=GRADE[i],label=str(i) if i<5 else 'Missing') for i in range(6)],loc='lower center',bbox_to_anchor=(.54,.055),ncol=6,frameon=False,title='Toxicity grade',title_fontsize=6.8,fontsize=6.5,handlelength=1.3,columnspacing=1.2)
    foot(fig,'Flows are adjacent-visit subject counts, not inferred trajectories through all nodes  |  Composition includes missing states')
    pd.DataFrame(tables).to_csv(out/'toxicity-state-counts.csv',index=False)
    return finish(fig,out,'03-toxicity-state-flows','SIMULATED DATA, same 96 subjects as the rejected gallery. A–B: alluvial aggregation of actual subject-matched transitions between weeks 0/3/6/10. Band thickness is number of subjects; source-state color is used. Missing is a sixth state; nobody is dropped. Aggregation does not identify a continuous individual path through multiple nodes. Grade colors are discrete, not a continuous dose scale. C: weekly grade/missing counts as percentage of the full 48-subject group at every visit (not observed-only denominators). Each pair of bars is R/C. These are descriptive state counts, not confidence intervals or evidence of efficacy.',[source],['10.1038/s41467-026-78088-6 Fig2/Fig3: preserve patient states, denominators and missingness; original alluvial/composition adaptation.'])


def main():
    raise ValueError("This invented-composition gallery was rejected by the owner. Use source_layout_examples.py with a specific published figure.")
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out)
    if out.exists() and any(out.iterdir()):p.error('Choose a new or empty directory.')
    out.mkdir(parents=True,exist_ok=True)
    with plt.rc_context(RC):result={'imaging':imaging(out),'plans':plans(out),'toxicity':toxicity(out)}
    (out/'gallery-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:{'size_mm':v['pdf_size_mm'],'off_page_text':v['off_page_text'],'forbidden_artists':v['point_line_artist_count']} for k,v in result.items()}))


if __name__=='__main__':main()
