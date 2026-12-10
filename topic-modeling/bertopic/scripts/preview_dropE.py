import warnings; warnings.filterwarnings("ignore")
import btcommon as b, pandas as pd
from bertopic import BERTopic
from sklearn.feature_extraction.text import CountVectorizer
Ew = {"enhance","improve","increase","promote","foster","strengthen"}
extra = set().union(*[b._inflect(w) for w in Ew]) | {"improvement","improvements","enhancement","enhancing","promoting","fostering","strengthening","increasing","increased","improving"}
b.STOP_WORDS = sorted(set(b.STOP_WORDS) | extra)
corp = pd.read_csv(f"{b.OUT}/corpus_clean.csv"); docs = corp.text_embed.map(b.repr_text).tolist(); b.set_vocabulary(docs)
df = pd.read_csv(f"{b.OUT}/doc_topics.csv")
m = BERTopic.load(f"{b.OUT}/model")
m.update_topics(docs, topics=df.topic.tolist(), vectorizer_model=b.make_vectorizer(), ctfidf_model=m.ctfidf_model)
old = pd.read_csv(f"{b.OUT}/topic_table_raw.csv")
for t in range(5):
    new = [w for w,_ in m.get_topic(t)[:10]]; o = old.ctfidf[t].split(", ")
    print(f"K{t}: {', '.join(new)}\n   out: {[w for w in o if w not in new]}  in: {[w for w in new if w not in o]}")
print(sorted(extra & set(w for d in docs for w in d.lower().split())))
