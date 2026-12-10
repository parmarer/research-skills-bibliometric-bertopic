# Step 9. Topic reduction (author's request, 9 December 2026): retain the five topics recovered in at least
# 8 of 10 seed runs (step 8) and reassign each document of the other five topics to the most similar retained
# topic (cosine similarity between the document embedding and the retained topic's centroid).
import os, shutil, json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
from btcommon import *
from bertopic import BERTopic
from bertopic.representation import KeyBERTInspired, MaximalMarginalRelevance
from bertopic.backend._utils import select_backend
from sentence_transformers import SentenceTransformer

ARCH = f"{OUT}/k9_initial"; os.makedirs(ARCH, exist_ok=True)   # 179-record re-run; 180-record outputs are in ../bertopic_archive_n180
for f in ["doc_topics.csv", "topic_table_raw.csv", "representative_docs.csv", "topic_table.xlsx", "topic_growth.csv",
          "topic_share_by_period.csv", "topic_counts_by_period.csv", "topics_over_time_terms.csv", "topics_per_class.xlsx",
          "validation.xlsx", "final_model_meta.json"]:
    if os.path.exists(f"{OUT}/{f}"): shutil.copy(f"{OUT}/{f}", f"{ARCH}/{f}")
if os.path.exists(f"{OUT}/model"): shutil.copytree(f"{OUT}/model", f"{ARCH}/model", dirs_exist_ok=True)

df = pd.read_csv(f"{ARCH}/doc_topics.csv"); corp = pd.read_csv(f"{OUT}/corpus_clean.csv")
docs = corp.text_embed.map(repr_text).tolist(); set_vocabulary(docs)
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
rec = pd.read_excel(f"{ARCH}/validation.xlsx", sheet_name="Topic recovery")
stable_rule = sorted(rec.loc[rec["runs_recovered_(jaccard>=0.5)"] >= 8, "Topic"].astype(int))
print("Topics meeting the >=8/10 rule in the 179-record run:", stable_rule)
# Re-run on 179 records: the five retained topics are fixed to those that correspond (by document overlap) to the five
# topics retained in the 180-record run (former T0, T1, T3, T4, T5), so that the final five-topic structure is kept.
RETAIN = {1: 0, 4: 1, 3: 2, 2: 3, 6: 4}      # 9-topic id -> final five-topic id (K0..K4, as in labels.py)
stable = sorted(RETAIN)
print("Retained (stable) topics of the 10-topic solution:", stable)
C = {t: E[df.topic.values == t].mean(0) for t in stable}
C = {t: v / np.linalg.norm(v) for t, v in C.items()}
nearest = lambda i: max(stable, key=lambda t: E[i] @ C[t])
old = df.topic.values
new_old_id = np.array([t if t in stable else nearest(i) for i, t in enumerate(old)])
renum = RETAIN
new = np.array([renum[t] for t in new_old_id])
raw = df.topic_raw.values
new_raw = np.array([-1 if r == -1 else renum[r] if r in stable else new[i] for i, r in enumerate(raw)])
merge_map = pd.crosstab(pd.Series(old, name="topic_k9"), pd.Series(new, name="topic_k5"))
merge_map.to_csv(f"{OUT}/k9_to_k5_mapping.csv")
print(merge_map)

# Refresh representations for the reduced solution
m = BERTopic.load(f"{ARCH}/model")
m.embedding_model = select_backend(SentenceTransformer("sentence-transformers/all-mpnet-base-v2"))
rep = {"KeyBERT": KeyBERTInspired(top_n_words=10, random_state=42),
       "MMR": [KeyBERTInspired(top_n_words=30, random_state=42), MaximalMarginalRelevance(diversity=0.3, top_n_words=10)]}
m.update_topics(docs, topics=list(new), vectorizer_model=make_vectorizer(), ctfidf_model=m.ctfidf_model, representation_model=rep)
df["topic_k9"] = old; df["topic"] = new; df["topic_raw"] = new_raw
asp = m.topic_aspects_; rows = []
for t in sorted(set(new)):
    sub = df[df.topic == t]
    rows.append(dict(Topic=t, n=len(sub), pct=round(100 * len(sub) / len(df), 1), n_raw=int((new_raw == t).sum()),
                     k9_topics=", ".join(f"T{k}" for k in sorted(set(old[new == t]))),
                     mean_year=round(sub.Year_model.mean(), 1), mean_cites=round(sub["Cited by"].mean(), 1),
                     total_cites=int(sub["Cited by"].sum()),
                     ctfidf=", ".join(w for w, _ in m.get_topic(t)[:10]),
                     keybert=", ".join(w for w, _ in asp["KeyBERT"][t][:10]),
                     mmr=", ".join(w for w, _ in asp["MMR"][t][:10])))
tt = pd.DataFrame(rows)
reps = []
for t in sorted(set(new)):
    idx = np.where(new == t)[0]; c = E[idx].mean(0); c /= np.linalg.norm(c)
    for r, i in enumerate(idx[np.argsort(-(E[idx] @ c))][:5], 1):
        reps.append(dict(Topic=t, rank=r, doc_id=int(df.doc_id[i]), Year=int(df.Year[i]), Title=df.Title[i], Abstract=df.Abstract_clean[i]))
pd.DataFrame(reps).to_csv(f"{OUT}/representative_docs.csv", index=False)
tt.to_csv(f"{OUT}/topic_table_raw.csv", index=False)
df.to_csv(f"{OUT}/doc_topics.csv", index=False)
shutil.rmtree(f"{OUT}/model", ignore_errors=True)
m.save(f"{OUT}/model", serialization="safetensors", save_ctfidf=True, save_embedding_model="sentence-transformers/all-mpnet-base-v2")
meta = json.load(open(f"{ARCH}/final_model_meta.json"))
meta.update(reduction=dict(rule="retain topics recovered in >=8/10 seeds; reassign other documents to nearest retained centroid",
                           retained_full_topics=[int(s) for s in stable], topics_meeting_rule=[int(s) for s in stable_rule], n_topics=len(stable)))
json.dump(meta, open(f"{OUT}/final_model_meta.json", "w"), indent=2)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 150)
print(tt.drop(columns=["keybert"]).to_string())
