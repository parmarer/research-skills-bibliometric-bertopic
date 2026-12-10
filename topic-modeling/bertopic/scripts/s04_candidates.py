# Step 4. Select the final configuration: the five highest-composite configurations (duplicates with identical
# results removed) are refitted with ten UMAP seeds; the one with the highest mean pairwise ARI and a median of
# 6-12 topics is selected.
import json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
from btcommon import *
from sklearn.metrics import adjusted_rand_score as ari
df = pd.read_csv(f"{OUT}/corpus_clean.csv"); docs = df.text_embed.map(repr_text).tolist(); set_vocabulary(docs)
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
g = pd.read_csv(f"{OUT}/grid_results.csv").dropna(subset=["composite"])
g = g.drop_duplicates(subset=["n_topics", "outlier_pct", "npmi", "c_v", "diversity"]).head(5)
res = []
for _, r in g.iterrows():
    cfg = (int(r.n_neighbors), int(r.min_cluster_size), int(r.min_samples))
    runs = [np.array(make_model(*cfg, seed=s).fit_transform(docs, E)[0]) for s in range(10)]
    a = [ari(runs[i], runs[j]) for i in range(10) for j in range(i + 1, 10)]
    ks = [len(set(x) - {-1}) for x in runs]
    res.append(dict(n_neighbors=cfg[0], min_cluster_size=cfg[1], min_samples=cfg[2], composite=r.composite,
                    mean_ARI=round(np.mean(a), 3), K_min=min(ks), K_median=float(np.median(ks)), K_max=max(ks),
                    mean_outlier_pct=round(np.mean([(x == -1).mean() * 100 for x in runs]), 1)))
res = pd.DataFrame(res)
ok = res[res.K_median.between(6, 12)]
best = ok.sort_values("mean_ARI", ascending=False).iloc[0]
res["selected_by_rule_n179"] = (res.n_neighbors == best.n_neighbors) & (res.min_cluster_size == best.min_cluster_size) & (res.min_samples == best.min_samples)
# Re-run on 179 records (10 December 2026, author's decision): the configuration selected on 180 records is kept
# fixed; the configuration the rule selects on 179 records is saved for reference only.
FIXED = dict(n_neighbors=15, min_cluster_size=6, min_samples=2)
res["used_in_final_model"] = (res.n_neighbors == 15) & (res.min_cluster_size == 6) & (res.min_samples == 2)
res.to_csv(f"{OUT}/candidate_stability.csv", index=False)
json.dump(dict(n_neighbors=int(best.n_neighbors), min_cluster_size=int(best.min_cluster_size), min_samples=int(best.min_samples)),
          open(f"{OUT}/selected_config_retuned_n179.json", "w"))
json.dump(FIXED, open(f"{OUT}/selected_config.json", "w"))
print(res.to_string())
