import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, pandas as pd
from matplotlib import font_manager as fm
fp='/mnt/project-files/bibliometric/fonts/ChulaCharasNewReg.ttf'
fm.fontManager.addfont(fp); plt.rcParams['font.family']=fm.FontProperties(fname=fp).get_name()
K='/mnt/project-files/topic-modeling/bertopic/k10_initial/'; O='/mnt/project-files/manuscript/k10/figures/'
g=pd.read_csv(K+'topic_growth.csv').set_index('Topic')
sh=pd.read_csv(K+'topic_share_by_period.csv').set_index('topic')
lab={0:'T1 Faculty mentoring & capacity building',1:'T2 Action research competence',2:"T3 Language teachers' research engagement",3:'T4 Measuring research competence',4:'T5 Practitioner research & supervision',5:'T6 Digital research competence',6:'T7 System-level capacity building',7:'T8 Research-rich teaching profession',8:'T9 International publishing capacity',9:'T10 Non-traditional HE research profiles'}
cols=plt.cm.tab10.colors
# F share by period 2x5
fig,axs=plt.subplots(2,5,figsize=(15,6.2),sharey=True)
per=['2007–2011','2012–2016','2017–2021','2022–2026']
for t,ax in zip(range(10),axs.flat):
    ax.plot(range(4),sh.loc[t].values,marker='o',color=cols[t],lw=2)
    ax.set_title(lab[t],fontsize=10.5); ax.set_xticks(range(4)); ax.set_xticklabels(per,fontsize=8.5,rotation=30)
    ax.grid(alpha=.3)
for ax in axs[:,0]: ax.set_ylabel("% of period's documents")
fig.suptitle('Topic share by period (2007–2011 n = 20; 2012–2016 n = 27; 2017–2021 n = 32; 2022–2026 n = 101)',fontsize=12)
fig.tight_layout(); fig.savefig(O+'Fig_k10_share_by_period.png',dpi=250)
# quadrant
fig,ax=plt.subplots(figsize=(9,6.5))
x=g['prevalence_pct']; y=g['share_change_pp']
ax.axvline(x.median(),ls='--',c='grey',lw=1); ax.axhline(y.median(),ls='--',c='grey',lw=1)
off={1:(0,40),3:None,5:(-18,0),2:(20,-22),8:(14,0),9:(14,0),4:(20,0),7:(20,0),6:(18,0),0:(0,36)}
for t in g.index:
    ax.scatter(x[t],y[t],s=g.loc[t,'n']*25,color=cols[t],alpha=.8,edgecolor='k',lw=.5)
    if off[t] is None: continue
    dx,dy=off[t]; txt=lab[t] if t!=1 else lab[1]+'\n'+lab[3]
    ax.annotate(txt,(x[t],y[t]),xytext=(dx,dy),textcoords='offset points',fontsize=10,ha='center' if dx==0 else ('right' if dx<0 else 'left'),va='center')
ax.set_xlim(2,24); ax.set_ylim(-18,17)
ax.set_xlabel('Prevalence (% of all documents)'); ax.set_ylabel('Change in share, 2022–2026 vs 2007–2021 (percentage points)')
ax.set_title('Topic prevalence and growth (dashed lines: medians; T2 and T4 share the same position)',fontsize=11)
fig.tight_layout(); fig.savefig(O+'Fig_k10_prevalence_growth.png',dpi=250)
