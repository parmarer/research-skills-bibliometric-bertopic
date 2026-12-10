import pandas as pd, numpy as np, json, itertools
import pymannkendall as mk
B='/mnt/project-files/topic-modeling/bertopic/'
dt=pd.read_csv(B+'doc_topics.csv'); bc=pd.read_csv('/mnt/project-files/bibliometric/tables/document_level_bibliometric_codes.csv')
print(len(dt), dt.topic.value_counts().to_dict())
dt['Y']=dt['Year'].clip(upper=2026)
tab=pd.crosstab(dt.Y,dt.topic); share=tab.div(tab.sum(1),axis=0)
res={}
for t in range(5):
    r=mk.original_test(share[t].values)
    res[t]=dict(trend=r.trend,p=round(r.p,4),tau=round(r.Tau,3),sen=round(r.slope*100,2))
print(res)
# counts test too
for t in range(5):
    r=mk.original_test(tab[t].values); print('count',t,r.trend,round(r.p,4),round(r.Tau,3))
# centroid similarity
E=np.load(B+'embeddings/embeddings_mpnet.npy'); print(E.shape)
E=E/np.linalg.norm(E,axis=1,keepdims=True)
C=np.vstack([E[(dt.topic==t).values].mean(0) for t in range(5)]); C=C/np.linalg.norm(C,axis=1,keepdims=True)
S=C@C.T; print(np.round(S,3))
# country/inst distributions
m=dt[['EID','topic','Cited by','Title','Year','Authors']].merge(bc[['EID','Countries','Institutions']],on='EID')
print(len(m))
rows=[]
for _,r in m.iterrows():
    for c in str(r.Countries).split('; '): rows.append((c,r.topic))
cdf=pd.DataFrame(rows,columns=['c','t']); ct=pd.crosstab(cdf.c,cdf.t); ct=ct.loc[ct.sum(1).sort_values(ascending=False).index]
print(ct.head(12))
rows=[]
for _,r in m.iterrows():
    for c in str(r.Institutions).split('; '): rows.append((c,r.topic))
idf=pd.DataFrame(rows,columns=['c','t']); it=pd.crosstab(idf.c,idf.t); it=it.loc[it.sum(1).sort_values(ascending=False).index]
print(it.head(18))
# most cited per topic
for t in range(5):
    x=m[m.topic==t].sort_values('Cited by',ascending=False).head(3)
    print(t, x[['Authors','Year','Cited by','Title']].to_string())
json.dump(dict(mk=res,S=S.round(3).tolist()),open('ana_t.json','w'))
tab.to_csv('annual_counts.csv'); share.to_csv('annual_share.csv')
