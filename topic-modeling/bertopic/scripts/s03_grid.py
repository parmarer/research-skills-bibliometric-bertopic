# Step 3. Tuning grid: n_neighbors x min_cluster_size x min_samples (36 runs, mpnet embeddings)
import itertools, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from btcommon import *
from bertopic.vectorizers import ClassTfidfTransformer

df = pd.read_csv(f"{OUT}/corpus_clean.csv")
docs = df["text_embed"].map(repr_text).tolist(); set_vocabulary(docs)
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
texts = tokenised(docs)
rows = []
for nn, mcs, ms in itertools.product([5, 10, 15], [5, 6, 8, 10], [2, 3, 5]):
    m = make_model(nn, mcs, ms)
    topics, _ = m.fit_transform(docs, E)
    t = np.array(topics); k = len(set(t) - {-1})
    tw = topic_words(m)
    rows.append(dict(n_neighbors=nn, min_cluster_size=mcs, min_samples=ms, n_topics=k,
                     outlier_pct=round(100 * (t == -1).mean(), 1),
                     npmi=round(coherence(tw, texts, "c_npmi"), 4) if k > 1 else np.nan,
                     c_v=round(coherence(tw, texts, "c_v"), 4) if k > 1 else np.nan,
                     diversity=round(diversity(m), 3) if k > 1 else np.nan,
                     largest_topic_pct=round(100 * pd.Series(t[t != -1]).value_counts().max() / len(t), 1) if k else np.nan))
    print(rows[-1], flush=True)
g = pd.DataFrame(rows)
# Composite (eligible: 5-15 topics, outliers <= 40%): z(NPMI) + z(C_v) + z(diversity) - z(outlier share)
el = g[(g.n_topics.between(5, 15)) & (g.outlier_pct <= 40)].copy()
z = lambda s: (s - s.mean()) / s.std(ddof=0)
el["composite"] = (z(el.npmi) + z(el.c_v) + z(el.diversity) - z(el.outlier_pct)).round(3)
g = g.merge(el[["n_neighbors", "min_cluster_size", "min_samples", "composite"]], how="left")
g.sort_values("composite", ascending=False).to_csv(f"{OUT}/grid_results.csv", index=False)
print(g.sort_values("composite", ascending=False).head(10).to_string())
