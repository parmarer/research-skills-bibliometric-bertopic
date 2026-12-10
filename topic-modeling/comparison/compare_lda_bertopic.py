import pickle, re, json, numpy as np, pandas as pd, spacy, statsmodels.api as sm
from sklearn.metrics import adjusted_rand_score as ARI, normalized_mutual_info_score as NMI, adjusted_mutual_info_score as AMI
from scipy.optimize import linear_sum_assignment
from scipy.stats import chi2_contingency
from gensim.corpora import Dictionary
from gensim.models.coherencemodel import CoherenceModel
S="/tmp/claude-0/-home-user/8c152059-0a7a-521e-afa4-4493552b6d4d/scratchpad/"
L="/mnt/project-files/topic-modeling/lda/"; B="/mnt/project-files/topic-modeling/bertopic/"
OUT=S+"cmp/"; import os; os.makedirs(OUT,exist_ok=True)
P=pickle.load(open(S+"lda/prep.pkl","rb")); docs=P["docs"]; vocab=set(P["vocab"])
lda=pd.read_csv(L+"lda_document_topics.csv"); bt=pd.read_csv(B+"doc_topics.csv")
d=lda.merge(bt[["EID","topic","topic_k10","topic_raw","Year_model"]],on="EID",how="inner"); assert len(d)==180
LL={1:"L1 Faculty research capacity (HE)",2:"L2 Action research & PD, school teachers",3:"L3 Measuring research competence/literacy",4:"L4 Collaborative capacity building, teacher ed."}
BL={0:"B0 Faculty research capacity & publishing",1:"B1 Teachers' action research",2:"B2 Measuring research competence",3:"B3 Teacher education research capacity",4:"B4 Digital research competence"}
a,b=d.dominant.values,d.topic.values
res={}
res["ARI"]=ARI(a,b); res["NMI"]=NMI(a,b); res["AMI"]=AMI(a,b)
ct=pd.crosstab(d.dominant.map(LL),d.topic.map(BL)); chi2,p,_,_=chi2_contingency(ct)
res["CramersV"]=np.sqrt(chi2/(180*(min(ct.shape)-1))); res["chi2_p"]=p
# many-to-one mapping: each BERTopic topic -> LDA topic with max overlap
m=ct.values.argmax(0); res["purity_B_to_L"]=ct.values.max(0).sum()/180; res["purity_L_to_B"]=ct.values.max(1).sum()/180
# one-to-one Hungarian over 4 LDA x 5 B
i,j=linear_sum_assignment(-ct.values); res["hungarian_agreement"]=ct.values[i,j].sum()/180
res["hungarian_pairs"]=[(ct.index[x],ct.columns[y]) for x,y in zip(i,j)]
# merged scheme: B4 digital -> L3 measuring? use B->L argmax mapping
res["B_to_L_map"]={ct.columns[k]:ct.index[m[k]] for k in range(5)}
# confident docs only
conf=d.dominant_p>=0.6; res["n_conf"]=int(conf.sum()); res["ARI_conf"]=ARI(a[conf],b[conf]); res["NMI_conf"]=NMI(a[conf],b[conf])
# baseline: random permutation null
rng=np.random.default_rng(1); null=[ARI(a,rng.permutation(b)) for _ in range(2000)]; res["ARI_null_95"]=float(np.percentile(null,95))
# k10 supplementary
res["ARI_k10"]=ARI(a,d.topic_k10); res["NMI_k10"]=NMI(a,d.topic_k10)
ct10=pd.crosstab(d.dominant.map(LL),d.topic_k10)
# soft: mean LDA theta within each BERTopic topic
soft=d.groupby(d.topic.map(BL))[[f"theta_T{t}" for t in range(1,5)]].mean().round(3); soft.columns=[LL[t] for t in range(1,5)]
ct.to_csv(OUT+"crosstab_dominant.csv"); ct10.to_csv(OUT+"crosstab_lda_vs_bertopic_k10.csv"); soft.to_csv(OUT+"mean_lda_theta_by_bertopic_topic.csv")
# row/col percentages
ct_row=(ct.div(ct.sum(1),axis=0)*100).round(1)
# ---- keyword overlap + coherence on common reference (LDA tokenisation)
nlp=spacy.load("en_core_web_sm",disable=["ner","parser"])
def norm(term):
    t=term.strip().lower().replace("-"," ")
    toks=[x.lemma_.lower() if "_" not in x.text else x.text for x in nlp(t) if x.is_alpha or "_" in x.text]
    c="_".join(toks); c=re.sub("_+","_",c)
    return c
lt=pd.read_csv(L+"lda_topics_K4.csv"); btt=pd.read_csv(B+"topic_table_raw.csv")
LT={int(r.Topic[1:]):[w.strip() for w in r.top_terms_probability.split(",")][:10] for r in lt.itertuples()}
BTraw={int(r.Topic):[w.strip() for w in r.ctfidf.split(",")][:10] for r in btt.itertuples()}
BT={k:[norm(w) for w in v] for k,v in BTraw.items()}
def jac(x,y): return len(set(x)&set(y))/len(set(x)|set(y))
J=pd.DataFrame([[jac(LT[l],BT[k]) for k in range(5)] for l in range(1,5)],index=[LL[l] for l in range(1,5)],columns=[BL[k] for k in range(5)]).round(3)
shared={(LL[l],BL[k]):sorted(set(LT[l])&set(BT[k])) for l in range(1,5) for k in range(5)}
J.to_csv(OUT+"keyword_jaccard_top10.csv")
dic=Dictionary(docs)
def coh(tops,kind):
    tt=[[w for w in t if w in dic.token2id] for t in tops]
    cm=CoherenceModel(topics=tt,texts=docs,dictionary=dic,coherence=kind,topn=min(len(x) for x in tt))
    return cm.get_coherence_per_topic()
coverage={BL[k]:f"{sum(w in dic.token2id for w in BT[k])}/10" for k in range(5)}
Ltops=[LT[l] for l in range(1,5)]; Btops=[BT[k] for k in range(5)]
def div(tops): allw=[w for t in tops for w in t]; return len(set(allw))/len(allw)
coh_rows=[]
for name,tops,labs in [("LDA K=4",Ltops,[LL[l] for l in range(1,5)]),("BERTopic K=5",Btops,[BL[k] for k in range(5)])]:
    cv=coh(tops,"c_v"); cn=coh(tops,"c_npmi"); cu=coh(tops,"u_mass")
    for lab,x,y,z in zip(labs,cv,cn,cu): coh_rows.append(dict(model=name,topic=lab,c_v=x,c_npmi=y,u_mass=z))
    coh_rows.append(dict(model=name,topic="MEAN",c_v=np.mean(cv),c_npmi=np.mean(cn),u_mass=np.mean(cu),diversity_top10=div(tops)))
# BERTopic k10 too
btk=pd.read_csv(B+"k10_initial/topic_table_raw.csv")
B10=[[norm(w) for w in str(r.ctfidf).split(",")][:10] for r in btk.itertuples()]
cv=coh(B10,"c_v"); cn=coh(B10,"c_npmi"); cu=coh(B10,"u_mass")
coh_rows.append(dict(model="BERTopic K=10 (initial)",topic="MEAN",c_v=np.mean(cv),c_npmi=np.mean(cn),u_mass=np.mean(cu),diversity_top10=div(B10)))
C=pd.DataFrame(coh_rows).round(4); C.to_csv(OUT+"coherence_diversity_common_reference.csv",index=False)
# ---- trends: unified doc-level logistic (dominant topic ~ year), shares by period
d["yr"]=d.Year_model.clip(upper=2026); d["late"]=(d.yr>=2022).astype(int); d["rec"]=np.where(d.yr>=2025,"2025-2026",np.where(d.yr>=2022,"2022-2024","2007-2021"))
tr=[]
for name,col,labs in [("LDA","dominant",LL),("BERTopic","topic",BL)]:
    for k,lab in labs.items():
        y=(d[col]==k).astype(int); X=sm.add_constant((d.yr-2016)/10)
        f=sm.Logit(y,X).fit(disp=0); ci=np.exp(f.conf_int().iloc[1])
        sh={g:100*y[d.rec==g].mean() for g in ["2007-2021","2022-2024","2025-2026"]}
        row=dict(method=name,topic=lab,n=int(y.sum()),share_2007_2021=sh["2007-2021"],share_2022_2024=sh["2022-2024"],share_2025_2026=sh["2025-2026"],
                 OR_per_decade=np.exp(f.params.iloc[1]),OR_CI=f"{ci.iloc[0]:.2f}-{ci.iloc[1]:.2f}",p=f.pvalues.iloc[1],mean_year=d.yr[y==1].mean())
        if name=="LDA":
            o=sm.OLS(d[f"theta_T{k}"],X).fit(cov_type="HC3"); row["theta_slope_per_decade"]=o.params.iloc[1]; row["theta_p"]=o.pvalues.iloc[1]
        row["direction"]=("rising" if row["OR_per_decade"]>1 else "declining") if row["p"]<.05 else "no clear trend"
        tr.append(row)
T=pd.DataFrame(tr).round(4); T.to_csv(OUT+"trend_comparison.csv",index=False)
json.dump({k:(v if not isinstance(v,(np.floating,float)) else round(float(v),4)) for k,v in res.items()},open(OUT+"agreement_summary.json","w"),indent=1,default=str)
pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
print(json.dumps({k:(round(float(v),4) if isinstance(v,(float,np.floating)) else v) for k,v in res.items()},indent=1,default=str))
print(ct); print(ct_row); print(soft); print(ct10); print(J); print({k:v for k,v in shared.items() if v}); print(coverage); print(BT)
print(C.to_string()); print(T.to_string())
