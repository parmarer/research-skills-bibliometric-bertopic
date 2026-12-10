# Step 5. Final model: selected configuration, medoid seed, outlier reduction, representations
import warnings, json, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
from btcommon import *
import btcommon
from sklearn.metrics import adjusted_rand_score as ari
from sentence_transformers import SentenceTransformer
from bertopic.representation import KeyBERTInspired, MaximalMarginalRelevance

CFG = json.load(open(f"{OUT}/selected_config.json"))   # chosen in step 4
SEEDS = range(10)
df = pd.read_csv(f"{OUT}/corpus_clean.csv")
docs = df.text_embed.map(repr_text).tolist(); set_vocabulary(docs)
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")

# Medoid seed: the run whose assignments agree most (mean ARI) with the other nine
runs = {s: np.array(make_model(**CFG, seed=s).fit_transform(docs, E)[0]) for s in SEEDS}
mean_ari = {s: np.mean([ari(runs[s], runs[o]) for o in SEEDS if o != s]) for s in SEEDS}
seed = max(mean_ari, key=mean_ari.get)
print("mean ARI by seed:", {k: round(v, 3) for k, v in mean_ari.items()}, "-> medoid seed", seed)

st = SentenceTransformer("sentence-transformers/all-mpnet-base-v2")
rep = {"KeyBERT": KeyBERTInspired(top_n_words=10, random_state=42),
       "MMR": [KeyBERTInspired(top_n_words=30, random_state=42), MaximalMarginalRelevance(diversity=0.3, top_n_words=10)]}
model = make_model(**CFG, seed=seed, representation_model=rep)
model.embedding_model = st
from bertopic.backend._utils import select_backend
model.embedding_model = select_backend(st)
topics_raw, _ = model.fit_transform(docs, E)
topics_raw = np.array(topics_raw)
n_out_raw = int((topics_raw == -1).sum())

# Outlier reduction (embedding similarity, threshold 0.4), then refresh representations
topics_red = np.array(model.reduce_outliers(docs, topics_raw, strategy="embeddings", embeddings=E, threshold=0.4))
model.update_topics(docs, topics=list(topics_red), vectorizer_model=make_vectorizer(),
                    ctfidf_model=model.ctfidf_model, representation_model=rep)
n_out_red = int((topics_red == -1).sum())
print(f"Outliers: raw {n_out_raw} ({100*n_out_raw/len(docs):.1f}%), after reduction {n_out_red} ({100*n_out_red/len(docs):.1f}%)")

# Document-topic table
sim = None
df["topic_raw"] = topics_raw; df["topic"] = topics_red
tinfo = model.get_topic_info()
asp = model.topic_aspects_
rows = []
for t in sorted(set(topics_red)):
    sub = df[df.topic == t]
    rows.append(dict(Topic=t, n=len(sub), pct=round(100 * len(sub) / len(df), 1), n_raw=int((topics_raw == t).sum()),
                     mean_year=round(sub.Year_model.mean(), 1), mean_cites=round(sub["Cited by"].mean(), 1),
                     total_cites=int(sub["Cited by"].sum()),
                     ctfidf=", ".join(w for w, _ in model.get_topic(t)[:10]),
                     keybert=", ".join(w for w, _ in asp["KeyBERT"][t][:10]) if t in asp["KeyBERT"] else "",
                     mmr=", ".join(w for w, _ in asp["MMR"][t][:10]) if t in asp["MMR"] else ""))
tt = pd.DataFrame(rows)

# Representative documents: highest cosine similarity to the topic centroid (embedding space)
reps = []
for t in sorted(set(topics_red) - {-1}):
    idx = np.where(topics_red == t)[0]
    c = E[idx].mean(0); c /= np.linalg.norm(c)
    order = idx[np.argsort(-(E[idx] @ c))]
    for r, i in enumerate(order[:5], 1):
        reps.append(dict(Topic=t, rank=r, doc_id=int(df.doc_id[i]), Year=int(df.Year[i]), Title=df.Title[i],
                         Abstract=df.Abstract_clean[i]))
pd.DataFrame(reps).to_csv(f"{OUT}/representative_docs.csv", index=False)
tt.to_csv(f"{OUT}/topic_table_raw.csv", index=False)
df.drop(columns=["text_embed"]).to_csv(f"{OUT}/doc_topics.csv", index=False)
np.save(f"{OUT}/embeddings/umap_seed.npy", np.array([seed]))
model.save(f"{OUT}/model", serialization="safetensors", save_ctfidf=True,
           save_embedding_model="sentence-transformers/all-mpnet-base-v2")
json.dump(dict(config=CFG, seed=int(seed), mean_ari_by_seed={int(k): round(float(v), 4) for k, v in mean_ari.items()},
               outliers_raw=n_out_raw, outliers_reduced=n_out_red, threshold=0.4, vocabulary_size=len(btcommon.VOCAB)),
          open(f"{OUT}/final_model_meta.json", "w"), indent=2)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
print(tt[["Topic", "n", "n_raw", "mean_year", "mean_cites", "ctfidf"]].to_string())
print(tt[["Topic", "keybert", "mmr"]].to_string())
