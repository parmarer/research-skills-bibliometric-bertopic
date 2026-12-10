# Step 2. Sentence embeddings (computed once and saved)
import numpy as np, pandas as pd
from sentence_transformers import SentenceTransformer
OUT = "/mnt/project-files/topic-modeling/bertopic"
df = pd.read_csv(f"{OUT}/corpus_clean.csv")
docs = df["text_embed"].tolist()
for name, mid in [("mpnet", "sentence-transformers/all-mpnet-base-v2"),
                  ("bge", "BAAI/bge-base-en-v1.5"),
                  ("specter2", "allenai/specter2_base")]:
    m = SentenceTransformer(mid)
    m.max_seq_length = 512 if name != "mpnet" else 384
    E = m.encode(docs, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
    np.save(f"{OUT}/embeddings/embeddings_{name}.npy", E)
    ntok = [len(m.tokenizer(d)["input_ids"]) for d in docs]
    print(name, E.shape, "docs truncated:", sum(t > m.max_seq_length for t in ntok), "median tokens:", int(np.median(ntok)))
