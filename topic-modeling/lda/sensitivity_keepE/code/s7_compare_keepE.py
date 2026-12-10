"""Sensitivity: keep group E verbs. Fit K=4 (medoid seed), compare with main model."""
import pickle, json, numpy as np, pandas as pd, statsmodels.api as sm, pymannkendall as mk
from scipy.optimize import linear_sum_assignment
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.metrics import cohen_kappa_score
WORK="/tmp/claude-0/-home-user/193ec341-39ab-506f-ba74-e7d52cf0aea8/scratchpad/lda/"; OUT="/mnt/project-files/topic-modeling/lda/sensitivity_keepE/"
K=4; E=["enhance","improve","increase","promote","foster","strengthen"]
P=pickle.load(open(WORK+"prep_keepE.pkl","rb")); F=pickle.load(open(WORK+"final.pkl","rb")); M0=pickle.load(open(WORK+"prep.pkl","rb"))
X,vocab=P["X"],np.array(P["vocab"]); df=F["df"]; theta0=F["theta"]; phi0=F["phi"]; voc0=np.array(M0["vocab"])
res=[r for r in pickle.load(open(WORK+"k_runs_keepE.pkl","rb")) if r["K"]==K]
J=lambda a,b: len(set(a)&set(b))/len(set(a)|set(b))
def match(A,B):
    M=np.array([[J(x,y) for y in B] for x in A]); i,j=linear_sum_assignment(-M); return M,i,j
avg=[np.mean([ (lambda m: m[0][m[1],m[2]].mean())(match(a["tops"],b["tops"])) for b in res if b is not a]) for a in res]
seed=res[int(np.argmax(avg))]["seed"]
lda=LatentDirichletAllocation(n_components=K,learning_method="batch",max_iter=100,random_state=12345+seed).fit(X)
th=lda.transform(X); th/=th.sum(1,keepdims=True); phi=lda.components_/lda.components_.sum(1,keepdims=True)
top=lambda p,v,t,n=10: list(v[p[t].argsort()[::-1][:n]])
main_tops=[top(phi0,voc0,t) for t in range(K)]; new_tops=[top(phi,vocab,t) for t in range(K)]
# align new topics to main topics: Hungarian on correlation of document-topic proportions
C=np.corrcoef(theta0.T,th.T)[:K,K:]; i,j=linear_sum_assignment(-C)
order=j[np.argsort(i)]; th=th[:,order]; phi=phi[order]; new_tops=[new_tops[o] for o in order]
pw=np.asarray(X.sum(0)).ravel()/X.sum()
rel=lambda t: list(vocab[(0.6*np.log(phi[t])+0.4*np.log(phi[t]/pw)).argsort()[::-1][:15]])
rows=[]
for t in range(K):
    stab=np.mean([ (lambda m: m[0][m[1],m[2]][np.where(m[1]==t)[0]][0])(match(new_tops,r["tops"])) for r in res])
    epos={w:int(np.where(phi[t].argsort()[::-1]==np.where(vocab==w)[0][0])[0][0])+1 for w in E if w in vocab}
    rows.append(dict(Topic=f"T{t+1}",theta_corr_with_main=C[t,order[t]] if False else np.corrcoef(theta0[:,t],th[:,t])[0,1],
        top10_jaccard_with_main=J(main_tops[t],new_tops[t]),mean_theta_main=theta0[:,t].mean(),mean_theta_keepE=th[:,t].mean(),
        dominant_main=int((theta0.argmax(1)==t).sum()),dominant_keepE=int((th.argmax(1)==t).sum()),stability_keepE=stab,
        top_terms_relevance_keepE=", ".join(rel(t)),top10_main=", ".join(main_tops[t]),top10_keepE=", ".join(new_tops[t]),
        E_verbs_in_top30=", ".join(f"{w}({r})" for w,r in sorted(epos.items(),key=lambda x:x[1]) if r<=30)))
comp=pd.DataFrame(rows)
d0,d1=theta0.argmax(1),th.argmax(1)
agree=(d0==d1).mean(); kappa=cohen_kappa_score(d0,d1)
ct=pd.crosstab(pd.Series(d0+1,name="main"),pd.Series(d1+1,name="keepE"))
# trends
yr=df.Year_coded.values; trows=[]
for t in range(K):
    for name,T in [("main",theta0),("keepE",th)]:
        y=pd.Series(T[:,t]).groupby(yr).mean(); n=pd.Series(yr).value_counts().sort_index()
        w=sm.WLS(y.values,sm.add_constant(y.index.values-2016.0),weights=n.values).fit(); m=mk.original_test(y.values)
        s,p=w.params[1]*10,w.pvalues[1]
        trows.append(dict(Topic=f"T{t+1}",model=name,slope_per_decade=s,p=p,mk_tau=m.Tau,mk_p=m.p,cls="hot" if p<.05 and s>0 else "cold" if p<.05 and s<0 else "stable"))
tr=pd.DataFrame(trows)
per=pd.concat({"main":pd.DataFrame(theta0,columns=[f"T{t+1}" for t in range(K)]).groupby(df.Period.values).mean(),
               "keepE":pd.DataFrame(th,columns=[f"T{t+1}" for t in range(K)]).groupby(df.Period.values).mean()})
rec=pd.concat({"main":pd.DataFrame(theta0,columns=[f"T{t+1}" for t in range(K)]).groupby(df.Recent.values).mean(),
               "keepE":pd.DataFrame(th,columns=[f"T{t+1}" for t in range(K)]).groupby(df.Recent.values).mean()})
# where E verbs occur: doc freq
Xd=(X>0).toarray(); edf={w:int(Xd[:,np.where(vocab==w)[0][0]].sum()) for w in E if w in vocab}
comp.round(4).to_csv(OUT+"keepE_topic_comparison.csv",index=False); tr.round(4).to_csv(OUT+"keepE_trend_comparison.csv",index=False)
per.round(4).to_csv(OUT+"keepE_period_comparison.csv"); rec.round(4).to_csv(OUT+"keepE_recent_comparison.csv"); ct.to_csv(OUT+"keepE_dominant_topic_crosstab.csv")
pd.DataFrame({"EID":df.EID,"Title":df.Title,"dominant_main":d0+1,"dominant_keepE":d1+1,**{f"theta_keepE_T{t+1}":th[:,t].round(4) for t in range(K)}}).to_csv(OUT+"keepE_document_topics.csv",index=False)
json.dump(dict(seed=12345+seed,agree=agree,kappa=kappa,E_docfreq=edf,changed=int((d0!=d1).sum())),open(OUT+"keepE_summary.json","w"),indent=1)
pd.set_option("display.width",250); pd.set_option("display.max_colwidth",200)
print(comp.drop(columns=["top10_main"]).round(3).to_string()); print("agree",agree,"kappa",kappa,"seed",12345+seed,"Edf",edf); print(ct); print(tr.round(3)); print(per.round(3)); print(rec.round(3))
