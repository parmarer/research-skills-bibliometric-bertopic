# Topic embeddings = mean document embedding of each topic (BERTopic's own definition). update_topics() does not
# recompute them, so after outlier reduction (step 5) and topic reduction (step 9) they are refreshed here.
import warnings, numpy as np, pandas as pd, shutil; warnings.filterwarnings("ignore")
from bertopic import BERTopic
OUT = "/mnt/project-files/topic-modeling/bertopic"
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
for path in [OUT, f"{OUT}/k9_initial"]:
    df = pd.read_csv(f"{path}/doc_topics.csv"); m = BERTopic.load(f"{path}/model")
    T = sorted(df.topic.unique())
    m.topic_embeddings_ = np.array([E[df.topic.values == t].mean(0) for t in T])
    shutil.rmtree(f"{path}/model")
    m.save(f"{path}/model", serialization="safetensors", save_ctfidf=True, save_embedding_model="sentence-transformers/all-mpnet-base-v2")
    print(path, m.topic_embeddings_.shape)
