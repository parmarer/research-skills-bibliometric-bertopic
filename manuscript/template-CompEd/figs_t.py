import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, pandas as pd, numpy as np, networkx as nx, json, itertools
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch
fp='/mnt/project-files/bibliometric/fonts/ChulaCharasNewReg.ttf'
fm.fontManager.addfont(fp); plt.rcParams['font.family']=fm.FontProperties(fname=fp).get_name()
O='/mnt/project-files/manuscript/template-CompEd/figures/'
B='/mnt/project-files/topic-modeling/bertopic/'; T='/mnt/project-files/bibliometric/tables/'
lab={0:'K1 Faculty research capacity\n& publishing',1:"K2 Teachers' action research\n& engagement",2:'K3 Measuring research\ncompetence',3:'K4 Teacher education\nresearch capacity',4:'K5 Digital research\ncompetence'}
lab1={k:v.replace('\n',' ') for k,v in lab.items()}
# Muted earthy palette (author's request, 10 Dec 2026)
col={0:'#7A4E3A',1:'#B5703F',2:'#C9A66B',3:'#6B7A4B',4:'#B8A48E'}
txtc={0:'white',1:'white',2:'#2E2620',3:'white',4:'#2E2620'}
COOL=['#7A4E3A','#B5703F','#C9A66B','#6B7A4B','#B8A48E','#9C5B4A','#8C8A5A','#D2B48C','#5E4B3C','#A3876A','#7F8F6A','#C48E6A','#4F5A3A','#E0CDB5']

# ---------- Fig 1 flowchart
fig,ax=plt.subplots(figsize=(11,6.2)); ax.axis('off'); ax.set_xlim(0,110); ax.set_ylim(0,62)
def bx(x,y,w,h,t,fc='#f2f2f2',fs=10.5):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.4',fc=fc,ec='k',lw=1))
    ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs)
def ar(x1,y1,x2,y2): ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',lw=1.2))
ax.text(14,59,'(i) Data retrieval and screening',ha='center',fontsize=12)
ax.text(52,59,'(ii) Performance and collaboration analysis',ha='center',fontsize=12)
ax.text(92,59,'(iii) Topic modelling and topic analysis',ha='center',fontsize=12)
bx(2,46,24,9,'Scopus search\n(TITLE-ABS-KEY, 2007 onwards)\nn = 796',fc='#F2E9DF')
bx(2,31,24,10,'Title-and-abstract screening\n(nine eligibility criteria;\nLLM-assisted, author-verified)',fc='#F2E9DF')
bx(2,16.5,24,10,'Included journal articles\nn = 180\n(title, abstract, keywords,\naffiliations, citations)',fc='#F2E9DF')
ar(14,46,14,41.6); ar(14,31,14,26.6)
bx(36,44,32,10,'Annual articles and citations\nProlific countries/regions and\ninstitutions (TP, TC, h-index)',fc='#ECEBDD')
bx(36,27,32,11,'Scientific collaboration\nCollaboration types, SCP/MCP,\nco-authorship networks of countries\nand institutions (Louvain)',fc='#ECEBDD')
bx(36,10,32,11,'Answers RQ1 and RQ2',fc='#ffffff')
ar(26.5,21,35.6,49); ar(26.5,21,35.6,32); ar(52,44,52,38.6); ar(52,27,52,21.6)
bx(76,46,32,9,'Text preparation\n(title + abstract + keywords;\nembedding and representation streams)',fc='#F4E4D7')
bx(76,33,32,9,'BERTopic: all-mpnet-base-v2, UMAP\nHDBSCAN, c-TF-IDF; 36-configuration\ngrid; seed stability; 10 topics reduced to 5',fc='#F4E4D7')
bx(76,17,32,12,'Topic labelling (LLM draft, author review)\nTopic proportions; Mann–Kendall trends;\ntopic similarity; topics by contributor\nand by year; emerging topics',fc='#F4E4D7')
bx(76,3,32,9,'Answers RQ3, RQ4 and RQ5',fc='#ffffff')
ax.plot([14,14,72,72],[15.4,1.5,1.5,50.5],color='k',lw=1.2); ar(72,50.5,75.6,50.5); ar(92,46,92,42.6); ar(92,33,92,29.6); ar(92,17,92,12.6)
fig.savefig(O+'Fig1_flowchart.png',dpi=250,bbox_inches='tight')

# ---------- collaboration networks among top-20
bc=pd.read_csv(T+'document_level_bibliometric_codes.csv'); c2=pd.read_csv(T+'T2_country_productivity.csv')
reg=dict(zip(c2.Country,c2.Region))
def net(field,top,fn,title,regfun,k=0.9):
    lists=[sorted(set(str(x).split('; '))) for x in bc[field]]
    tp=pd.Series([i for l in lists for i in l]).value_counts()
    nodes=list(tp.index[:top])
    G=nx.Graph()
    for n in nodes: G.add_node(n,tp=tp[n])
    for l in lists:
        for a,b in itertools.combinations([x for x in l if x in nodes],2):
            G.add_edge(a,b,weight=G[a][b]['weight']+1 if G.has_edge(a,b) else 1)
    groups=sorted(set(regfun(n) for n in nodes)); cmap=COOL
    gc={g:cmap[i%len(COOL)] for i,g in enumerate(groups)}
    order=sorted(nodes,key=lambda n:(regfun(n),-G.nodes[n]['tp']))
    N=len(order); pos={n:(np.cos(2*np.pi*i/N+np.pi/2),np.sin(2*np.pi*i/N+np.pi/2)) for i,n in enumerate(order)}
    fig,ax=plt.subplots(figsize=(12,9.5))
    for a,b,d in G.edges(data=True):
        ax.plot([pos[a][0],pos[b][0]],[pos[a][1],pos[b][1]],color='#A39586',lw=0.8+1.4*d['weight'],alpha=.7,zorder=1)
        if d['weight']>1:
            mx,my=(pos[a][0]+pos[b][0])/2,(pos[a][1]+pos[b][1])/2
            ax.text(mx,my,str(d['weight']),fontsize=9,ha='center',va='center',bbox=dict(fc='white',ec='none',pad=.3),zorder=2)
    for i,n in enumerate(order):
        x,y=pos[n]; ax.scatter(x,y,s=80+60*G.nodes[n]['tp'],color=gc[regfun(n)],edgecolor='#3E3128',lw=.5,zorder=3)
        ang=np.degrees(np.arctan2(y,x)); r=1.13
        ax.text(r*x,r*y,f"{n} ({G.nodes[n]['tp']})",ha='left' if x>0.05 else ('right' if x<-0.05 else 'center'),va='center',fontsize=9.5,zorder=4)
    for g in groups: ax.scatter([],[],color=gc[g],label=g,s=60)
    ax.legend(loc='center left',bbox_to_anchor=(1.12,0.5),fontsize=9.5,frameon=False)
    ax.set_xlim(-1.9,1.9); ax.set_ylim(-1.25,1.25); ax.set_aspect('equal')
    ax.set_title(title,fontsize=12); ax.axis('off')
    fig.savefig(O+fn,dpi=250,bbox_inches='tight')
    return G
Gc=net('Countries',20,'Fig4_top20_country_collab.png','Collaborations among the 20 most productive countries (node label: articles)',lambda n: reg.get(n,'Other'))
inst_country={}
for _,r in bc.iterrows():
    for i in str(r.Institutions).split('; '):
        inst_country.setdefault(i,str(r.Countries).split('; ')[0])
i4=pd.read_csv(T+'T4_institution_productivity.csv'); ic=dict(zip(i4.Institution,i4.Country))
Gi=net('Institutions',17,'Fig5_top_institution_collab.png','Collaborations among the 17 institutions with at least three articles (node label: articles)',lambda n: ic.get(n,inst_country.get(n,'Other')),k=1.2)
json.dump(dict(country_edges=[(a,b,d['weight']) for a,b,d in Gc.edges(data=True)],country_deg={n:Gc.degree(n) for n in Gc},inst_edges=[(a,b,d['weight']) for a,b,d in Gi.edges(data=True)],inst_nodes=list(Gi.nodes)),open('nets_t.json','w'),indent=0)

# ---------- annual topic proportion per topic
share=pd.read_csv('annual_share.csv',index_col=0); share.columns=[int(c) for c in share.columns]
cnt=pd.read_csv('annual_counts.csv',index_col=0)
mkr=json.load(open('ana_t.json'))['mk']
fig,axs=plt.subplots(1,5,figsize=(16,3.6),sharey=True)
for t,ax in zip(range(5),axs):
    y=share[t]*100; ax.bar(share.index,y,color=col[t],alpha=.85)
    z=np.polyfit(share.index,y,1); ax.plot(share.index,np.polyval(z,share.index),'k--',lw=1)
    r=mkr[str(t)]; ax.set_title(lab[t]+f"\nMann–Kendall tau = {r['tau']:.2f}, p = {r['p']:.3f}",fontsize=9.5)
    ax.set_xticks([2007,2012,2017,2022,2026]); ax.tick_params(labelsize=8); ax.grid(alpha=.3,axis='y')
axs[0].set_ylabel("Topic proportion (% of year's articles)")
fig.tight_layout(); fig.savefig(O+'Fig6_annual_topic_proportion.png',dpi=250)

# ---------- topic similarity graph
S=np.array(json.load(open('ana_t.json'))['S']); n=[45,30,28,60,17]
G=nx.Graph()
for i in range(5): G.add_node(i)
for i,j in itertools.combinations(range(5),2): G.add_edge(i,j,w=S[i,j])
pos=nx.spring_layout(G,weight='w',seed=3)
import math
ang={3:90,1:18,4:-54,2:-126,0:162}
pos={k:(math.cos(math.radians(a)),math.sin(math.radians(a))) for k,a in ang.items()}
fig,ax=plt.subplots(figsize=(8.5,6.5))
for i,j in itertools.combinations(range(5),2):
    s=S[i,j]; strong=s>=0.85
    ax.plot([pos[i][0],pos[j][0]],[pos[i][1],pos[j][1]],color='#5A4636' if strong else '#A39586',lw=(s-0.75)*25,ls='-' if strong else ':',alpha=.8,zorder=1)
    ax.text((pos[i][0]+pos[j][0])/2,(pos[i][1]+pos[j][1])/2,f'{s:.2f}',fontsize=9,ha='center',va='center',bbox=dict(fc='white',ec='none',pad=.5),zorder=2)
for i in range(5):
    ax.scatter(*pos[i],s=n[i]*45,color=col[i],edgecolor='#3E3128',zorder=3,alpha=1)
    dx,dy,ha={3:(0,0.33,'center'),0:(-0.3,0,'right'),1:(0.24,0,'left'),2:(0,-0.27,'center'),4:(0,-0.24,'center')}[i]; ax.text(pos[i][0]+dx,pos[i][1]+dy,lab[i],ha=ha,va='center',fontsize=10,zorder=4,bbox=dict(fc='white',ec='none',alpha=.8,pad=.5))
ax.set_xlim(-2.5,2.6); ax.set_ylim(-1.35,1.45); ax.axis('off')
ax.set_title('Similarity between topics (cosine similarity of topic centroids;\nsolid lines: at least 0.85; node size: number of articles)',fontsize=11)
fig.savefig(O+'Fig7_topic_similarity.png',dpi=250,bbox_inches='tight')

# ---------- topic distributions of prolific countries and institutions
dt=pd.read_csv(B+'doc_topics.csv')[['EID','topic']]; m=dt.merge(bc[['EID','Countries','Institutions']],on='EID')
def dist(field,top):
    rows=[(c,r.topic) for _,r in m.iterrows() for c in str(r[field]).split('; ')]
    d=pd.crosstab(pd.Series([a for a,_ in rows],name='c'),pd.Series([b for _,b in rows],name='t'))
    d=d.loc[d.sum(axis=1).sort_values(ascending=False).index[:top]]
    return d
cd=dist('Countries',12); idd=dist('Institutions',17)
fig,axs=plt.subplots(2,1,figsize=(10,12.5),gridspec_kw=dict(height_ratios=[12,17]))
for ax,d,tt in [(axs[0],cd,'(a) 12 most productive countries'),(axs[1],idd,'(b) 17 institutions with at least three articles')]:
    p=d.div(d.sum(axis=1),axis=0)*100; left=np.zeros(len(p))
    names=[f'{i} ({d.loc[i].sum()})' for i in p.index][::-1]
    for t in range(5):
        v=p[t].values[::-1] if t in p else np.zeros(len(p)); ax.barh(names,v,left=left,color=col[t],label=lab1[t])
        for k,(vv,ll) in enumerate(zip(v,left)):
            if vv>=12: ax.text(ll+vv/2,k,f'{vv:.0f}',ha='center',va='center',fontsize=7.5,color=txtc[t])
        left+=v
    ax.set_xlim(0,100); ax.set_title(tt,fontsize=11); ax.tick_params(labelsize=8.5); ax.set_xlabel('% of the contributor\'s articles')
axs[1].legend(loc='upper center',bbox_to_anchor=(0.35,-0.07),ncol=3,fontsize=9,frameon=False)
fig.tight_layout(); fig.savefig(O+'Fig8_topics_by_contributor.png',dpi=250,bbox_inches='tight')
cd.to_csv('t_country_topic.csv'); idd.to_csv('t_inst_topic.csv')

# ---------- topic distribution by year (100% stacked)
fig,ax=plt.subplots(figsize=(12,4.8)); bottom=np.zeros(len(share))
for t in range(5):
    ax.bar(share.index,share[t]*100,bottom=bottom,color=col[t],label=lab1[t]); bottom+=share[t].values*100
for x,nn in zip(share.index,cnt.sum(axis=1)): ax.text(x,101.5,str(nn),ha='center',fontsize=8)
ax.set_ylim(0,108); ax.set_xticks(share.index); ax.tick_params(axis='x',labelsize=8.5,rotation=45)
ax.set_ylabel("% of the year's articles"); ax.legend(ncol=5,fontsize=8.5,loc='upper center',bbox_to_anchor=(0.5,-0.18),frameon=False)
ax.set_title('Topic distribution by year (numbers above bars: articles per year; 2026 includes one article dated 2027)',fontsize=11)
fig.tight_layout(); fig.savefig(O+'Fig9_topics_by_year.png',dpi=250,bbox_inches='tight')
print('done')

# ---------- Fig. 2 annual articles and citations (cool-tone redraw for this manuscript)
a=pd.read_csv(T+'T1_annual_production.csv')
fig,ax=plt.subplots(figsize=(10,4.8))
ax.bar(a.Year,a.Documents,color='#7A4E3A',width=0.7,label='Articles')
for y,v in zip(a.Year,a.Documents):
    if v>=10: ax.text(y,v+0.4,str(v),ha='center',va='bottom',fontsize=10,color='#2E2620')
ax.set_xticks(a.Year); ax.set_xticklabels(a.Year,rotation=90); ax.set_ylabel('Number of articles')
ax.yaxis.grid(True,color='#EEE7DF'); ax.set_axisbelow(True)
ax2=ax.twinx(); ax2.plot(a.Year,a.Citations,color='#C9A66B',marker='o',lw=1.8,label='Citations')
ax2.set_ylabel('Number of citations'); ax2.set_ylim(0,a.Citations.max()*1.15)
for s_ in ('top',): ax.spines[s_].set_visible(False); ax2.spines[s_].set_visible(False)
h1,l1=ax.get_legend_handles_labels(); h2,l2=ax2.get_legend_handles_labels()
ax.legend(h1+h2,l1+l2,loc='upper left',frameon=False)
ax.set_title('Annual articles and citations, 2007–2027 (n = 180; 2027: one article in press)',loc='left',fontsize=11)
fig.tight_layout(); fig.savefig(O+'Fig2_annual_articles_citations.png',dpi=250,bbox_inches='tight'); plt.close(fig)
print('fig2 done')
