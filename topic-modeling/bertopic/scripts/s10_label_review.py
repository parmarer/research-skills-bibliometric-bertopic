# Step 10. Label-review pack: top 20 terms and example studies per topic (K=5 final, K=9 full solution; 179 records)
import warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
from btcommon import *
from bertopic import BERTopic
from bertopic.representation import KeyBERTInspired
from bertopic.backend._utils import select_backend
from sentence_transformers import SentenceTransformer
import labels, labels_k9
corp = pd.read_csv(f"{OUT}/corpus_clean.csv"); docs = corp.text_embed.map(repr_text).tolist(); set_vocabulary(docs)
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
emb = select_backend(SentenceTransformer("sentence-transformers/all-mpnet-base-v2"))
out = f"{OUT}/label_review/topic_label_review_top20.xlsx"
sheets = {}
for name, path, L in [("K5", OUT, labels), ("K9", f"{OUT}/k9_initial", labels_k9)]:
    df = pd.read_csv(f"{path}/doc_topics.csv"); m = BERTopic.load(f"{path}/model"); m.embedding_model = emb
    m.top_n_words = 20
    m.update_topics(docs, topics=df.topic.tolist(), vectorizer_model=make_vectorizer(), ctfidf_model=m.ctfidf_model,
                    representation_model={"KeyBERT": KeyBERTInspired(top_n_words=20, random_state=42)}, top_n_words=20)
    asp = m.topic_aspects_["KeyBERT"]; terms = []; summ = []; ex = []
    for t in sorted(df.topic.unique()):
        ct = m.get_topic(t)[:20]; kb = asp[t][:20]
        for r in range(20):
            terms.append({"Topic": t, "Current label (LLM draft)": L.LABELS[t][0] if r == 0 else "", "Rank": r + 1,
                          "c-TF-IDF term": ct[r][0] if r < len(ct) else "", "c-TF-IDF weight": round(ct[r][1], 4) if r < len(ct) else None,
                          "KeyBERT term": kb[r][0] if r < len(kb) else "", "KeyBERT similarity": round(kb[r][1], 3) if r < len(kb) else None})
        sub = df[df.topic == t]; idx = sub.index.values
        c = E[idx].mean(0); c /= np.linalg.norm(c); sim = E[idx] @ c
        summ.append({"Topic": t, "n": len(sub), "Current label (LLM draft)": L.LABELS[t][0], "Current description": L.LABELS[t][1],
                     "Top 20 c-TF-IDF terms": ", ".join(w for w, _ in ct), "Top 20 KeyBERT terms": ", ".join(w for w, _ in kb),
                     "Proposed label (author)": "", "Note": ""})
        order = list(idx[np.argsort(-sim)][:5])
        cited = [i for i in sub.sort_values("Cited by", ascending=False).index if i not in order][:2]
        for kind, ids in [("Closest to topic centre", order), ("Most cited (not above)", cited)]:
            for i in ids:
                r = df.loc[i]
                ex.append({"Topic": t, "Example type": kind, "Similarity to centre": round(float(E[i] @ c), 3),
                           "Year": int(r.Year), "First author": str(r.Authors).split(";")[0].split(",")[0],
                           "Title": r.Title, "Source": r["Source title"], "Country (first author)": r.Country_first,
                           "Cited by": int(r["Cited by"]), "Author keywords": r["Author Keywords"], "Abstract": r.Abstract_clean, "DOI": r.DOI})
    sheets[f"{name} summary"] = pd.DataFrame(summ); sheets[f"{name} top20 terms"] = pd.DataFrame(terms); sheets[f"{name} example studies"] = pd.DataFrame(ex)
with pd.ExcelWriter(out, engine="openpyxl") as xw:
    for n, d in sheets.items(): d.to_excel(xw, sheet_name=n, index=False)
from openpyxl import load_workbook; from openpyxl.styles import Alignment, Font
wb = load_workbook(out)
W = {"Current label (LLM draft)": 40, "Current description": 50, "Top 20 c-TF-IDF terms": 60, "Top 20 KeyBERT terms": 60, "Proposed label (author)": 35,
     "Note": 30, "Title": 50, "Abstract": 90, "Author keywords": 35, "Source": 25, "c-TF-IDF term": 28, "KeyBERT term": 32}
for ws in wb:
    for cell in ws[1]:
        cell.font = Font(bold=True); ws.column_dimensions[cell.column_letter].width = W.get(cell.value, 13)
    for row in ws.iter_rows(min_row=2):
        for cell in row: cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
wb.save(out); print(sheets["K5 summary"][["Topic", "Top 20 c-TF-IDF terms"]].to_string()); print(sheets["K9 summary"][["Topic", "Top 20 c-TF-IDF terms"]].to_string())
print(sheets["K5 example studies"][["Topic", "Example type", "Year", "Title"]].to_string())
