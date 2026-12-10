"""Stage 2: choose K by coherence (C_V, C_NPMI), 5-fold held-out perplexity, and seed stability."""
import pickle, itertools, numpy as np, pandas as pd
from joblib import Parallel, delayed
from scipy.optimize import linear_sum_assignment
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.model_selection import KFold
from gensim.corpora import Dictionary
from gensim.models.coherencemodel import CoherenceModel

WORK = "/tmp/claude-0/-home-user/193ec341-39ab-506f-ba74-e7d52cf0aea8/scratchpad/lda/"
OUT = "/mnt/project-files/topic-modeling/lda/sensitivity_keepE/"
P = pickle.load(open(WORK + "prep_keepE.pkl", "rb"))
X, vocab, docs = P["X"], np.array(P["vocab"]), P["docs"]
dictionary = Dictionary(docs)
KS = range(2, 16); SEEDS = list(range(10)); TOPN = 10

def fit(k, seed, Xfit=X):
    return LatentDirichletAllocation(n_components=k, learning_method="batch", max_iter=100,
                                     random_state=12345 + seed, n_jobs=1).fit(Xfit)

def top_terms(m, n=TOPN):
    return [list(vocab[c.argsort()[::-1][:n]]) for c in m.components_]

def run(k, seed):
    m = fit(k, seed)
    tops = top_terms(m)
    cv = CoherenceModel(topics=tops, texts=docs, dictionary=dictionary, coherence="c_v", processes=1).get_coherence()
    cn = CoherenceModel(topics=tops, texts=docs, dictionary=dictionary, coherence="c_npmi", processes=1).get_coherence()
    return dict(K=k, seed=seed, c_v=cv, c_npmi=cn, tops=tops)

def jacc(a, b): return len(set(a) & set(b)) / len(set(a) | set(b))

def perp(k, tr, te):
    m = fit(k, 0, X[tr]); return dict(K=k, perplexity=m.perplexity(X[te]))

res = Parallel(n_jobs=-1)(delayed(run)(k, s) for k in KS for s in SEEDS)
folds = list(KFold(5, shuffle=True, random_state=1).split(np.arange(X.shape[0])))
pres = Parallel(n_jobs=-1)(delayed(perp)(k, tr, te) for k in KS for tr, te in folds)

rows = []
for k in KS:
    rk = [r for r in res if r["K"] == k]
    # stability: match each pair of seeds' topics (Hungarian on Jaccard of top-10) and average
    stab = []
    for a, b in itertools.combinations(rk, 2):
        M = np.array([[jacc(x, y) for y in b["tops"]] for x in a["tops"]])
        i, j = linear_sum_assignment(-M); stab.append(M[i, j].mean())
    pk = [p["perplexity"] for p in pres if p["K"] == k]
    rows.append(dict(K=k, c_v_mean=np.mean([r["c_v"] for r in rk]), c_v_sd=np.std([r["c_v"] for r in rk]),
                     c_npmi_mean=np.mean([r["c_npmi"] for r in rk]), c_npmi_sd=np.std([r["c_npmi"] for r in rk]),
                     heldout_perplexity=np.mean(pk), perplexity_sd=np.std(pk),
                     stability_jaccard=np.mean(stab)))
tab = pd.DataFrame(rows)
tab.round(4).to_csv(OUT + "lda_k_selection.csv", index=False)
pickle.dump(res, open(WORK + "k_runs_keepE.pkl", "wb"))
print(tab.round(3).to_string(index=False))
