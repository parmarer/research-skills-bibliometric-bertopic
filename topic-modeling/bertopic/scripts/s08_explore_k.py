import warnings, copy, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
from btcommon import *
from bertopic import BERTopic
from labels import SHORT
df = pd.read_csv(f"{OUT}/doc_topics.csv"); corp = pd.read_csv(f"{OUT}/corpus_clean.csv")
docs = corp.text_embed.map(repr_text).tolist(); set_vocabulary(docs)
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
m = BERTopic.load(f"{OUT}/model")
h = m.hierarchical_topics(docs)
print(h[["Parent_ID","Child_Left_ID","Child_Right_ID","Distance"]].to_string())
# document-embedding centroid similarity
T = sorted(df.topic.unique()); C = np.array([E[df.topic.values == t].mean(0) for t in T]); C /= np.linalg.norm(C, axis=1)[:, None]
S = pd.DataFrame(C @ C.T, index=[SHORT[t][:18] for t in T], columns=T).round(2); print(S.to_string())
# merges produced by reduce_topics for K = 5..8 (on the documents' existing assignments)
for k in [8, 7, 6, 5]:
    mm = BERTopic.load(f"{OUT}/model")
    mm.topics_ = df.topic.tolist()
    mm.reduce_topics(docs, nr_topics=k)
    mp = pd.crosstab(df.topic, np.array(mm.topics_))
    groups = {}
    for t in T: groups.setdefault(int(mp.loc[t].idxmax()), []).append(t)
    print(k, sorted(groups.values()))
