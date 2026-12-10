# Step 7. Stability (10 seeds) and embedding sensitivity (BGE, SPECTER2) of the final configuration
import warnings, json, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
from btcommon import *
from sklearn.metrics import adjusted_rand_score as ari, normalized_mutual_info_score as nmi
import os
if os.environ.get("BT_LEVEL") == "full":
    from labels_k9 import SHORT
else:
    from labels import SHORT
df = pd.read_csv(f"{OUT}/doc_topics.csv"); corp = pd.read_csv(f"{OUT}/corpus_clean.csv")
docs = corp.text_embed.map(repr_text).tolist(); set_vocabulary(docs)
meta = json.load(open(f"{OUT}/final_model_meta.json")); CFG = meta["config"]
import os; os.makedirs(OUT, exist_ok=True)
final = df.topic.values; final_raw = df.topic_raw.values
texts = tokenised(docs)

def match(final, other):
    """For each final topic, best Jaccard overlap of document sets with any topic of another run."""
    out = {}
    for t in sorted(set(final)):
        A = set(np.where(final == t)[0]); best = 0
        for u in set(other) - {-1}:
            B = set(np.where(other == u)[0]); best = max(best, len(A & B) / len(A | B))
        out[t] = best
    return out

def nest(t):
    """Map each topic of a refitted run to the final topic with which it shares most documents (outliers stay -1),
    so that runs with more topics can be compared with the reduced solution."""
    if os.environ.get("BT_LEVEL") == "full": return np.array(t)   # full solution: no nesting
    t = np.array(t); out = t.copy()
    for u in set(t) - {-1}:
        out[t == u] = pd.Series(final[t == u]).mode().iloc[0]
    return out
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
rec = []; seeds = []
for s in range(10, 20):           # ten new seeds, not used in model selection
    m = make_model(**CFG, seed=s); t0 = np.array(m.fit_transform(docs, E)[0]); t = nest(t0)
    mask = (t != -1) & (final_raw != -1)
    seeds.append(dict(seed=s, n_topics_refit=len(set(t0) - {-1}), n_topics_after_nesting=len(set(t) - {-1}), outlier_pct=round(100 * (t == -1).mean(), 1),
                      ARI_vs_final=round(ari(final_raw, t), 3), NMI_vs_final=round(nmi(final_raw, t), 3)))
    rec.append(match(final, t))
seeds = pd.DataFrame(seeds)
rec = pd.DataFrame(rec)
stab = pd.DataFrame({"Topic": rec.columns, "label": [SHORT[t] for t in rec.columns],
                     "median_jaccard": rec.median().round(2).values,
                     "runs_recovered_(jaccard>=0.5)": (rec >= 0.5).sum().values})
sens = []
for name in ["bge", "specter2"]:
    Ex = np.load(f"{OUT}/embeddings/embeddings_{name}.npy")
    m = make_model(**CFG, seed=meta["seed"]); t0 = np.array(m.fit_transform(docs, Ex)[0]); t = nest(t0)
    mt = match(final, t)
    sens.append(dict(embedding=name, n_topics_refit=len(set(t0) - {-1}), outlier_pct=round(100 * (t == -1).mean(), 1),
                     ARI_vs_final=round(ari(final_raw, t), 3), NMI_vs_final=round(nmi(final_raw, t), 3),
                     topics_recovered=sum(v >= 0.5 for v in mt.values()), **{f"J_T{k}": round(v, 2) for k, v in mt.items()}))
sens = pd.DataFrame(sens)
# Final-model quality
from bertopic import BERTopic
fm = BERTopic.load(f"{OUT}/model")
tw = topic_words(fm)
q = dict(n_topics=len(tw), npmi=round(coherence(tw, texts, "c_npmi"), 4), c_v=round(coherence(tw, texts, "c_v"), 4),
         diversity=round(diversity(fm), 3))
with pd.ExcelWriter(f"{OUT}/validation.xlsx") as xw:
    pd.DataFrame([q]).to_excel(xw, sheet_name="Final model quality", index=False)
    seeds.to_excel(xw, sheet_name="Seed stability", index=False); stab.to_excel(xw, sheet_name="Topic recovery", index=False)
    sens.to_excel(xw, sheet_name="Embedding sensitivity", index=False)
pd.set_option("display.width", 250)
print(q); print(seeds.to_string()); print(seeds[["ARI_vs_final", "NMI_vs_final", "n_topics_refit"]].describe().round(3).to_string())
print(stab.to_string()); print(sens.to_string())
