import nbformat as nbf, re
nb = nbf.v4.new_notebook(); C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s)); code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))
def body(f):
    s = open(f).read()
    s = re.sub(r"^from btcommon import \*\n", "", s, flags=re.M); s = re.sub(r"^import btcommon\n", "", s, flags=re.M)
    s = re.sub(r"from btcommon import \*; import btcommon\n", "", s)
    s = re.sub(r"^from labels import .*\n", "", s, flags=re.M)
    s = s.replace("btcommon.VOCAB", "VOCAB")
    s = s.replace('OUT = "/mnt/project-files/topic-modeling/bertopic"\n', "")
    s = s.replace('SRC = Path("/mnt/project-files/screening/scopus-res-dev_included.csv")\n', "")
    s = s.replace('OUT = Path("/mnt/project-files/topic-modeling/bertopic")\nOUT.mkdir(parents=True, exist_ok=True)\n', "")
    return s
md("""# BERTopic topic modeling: research skills development of teachers and academic staff
Adapted from the CPB notebooks (`topmo_BERT_dev_res.ipynb`, `Research_Skills_EDA_Biblio_TopMo.ipynb`) for the 180 records retained at title-and-abstract screening.

**Changes from the CPB BERTopic notebook.** (1) Documents are title + abstract + author keywords, not titles only. (2) The embedding model reads natural text, so stop-word removal and lemmatisation are applied only to topic representations, not to the embedded text. (3) UMAP and HDBSCAN are tuned for 180 documents through a 36-configuration grid. (4) Outliers are reassigned by embedding similarity. (5) Topics over time, per-class analyses, growth indicators, seed stability and embedding sensitivity are added.

Runs in Google Colab or locally. Set `SRC` to the CSV of included records.""")
code("""# !pip -q install bertopic sentence-transformers umap-learn hdbscan gensim statsmodels openpyxl matplotlib
import os
from pathlib import Path
SRC = Path("/mnt/project-files/screening/scopus-res-dev_included.csv")
if not SRC.exists(): SRC = Path("scopus-res-dev_included.csv")      # Colab: upload the file first
OUT = "/mnt/project-files/topic-modeling/bertopic" if Path("/mnt/project-files").exists() else "bertopic_outputs"
Path(OUT, "embeddings").mkdir(parents=True, exist_ok=True)""")
md("## 0. Shared settings: stop words, vectorizer, model factory and evaluation helpers\nStop words follow the list confirmed by the author on 9 December 2026 (`topic-modeling/lda/stopword_suggestions.csv`): groups B (publisher text), C (abstract boilerplate) and D (search terms) are removed, with inflected forms added because this vectorizer does not lemmatise; group E (optional intervention verbs) is kept; group F phrases (for example research_skill, action_research, capacity_building) are joined before stop-word removal; group G words are protected.")
code(body("btcommon.py").replace("OUT = \"/mnt/project-files/topic-modeling/bertopic\"\n", ""))
md("## 1. Corpus preparation and record attributes\nCopyright and publisher statements are removed (CPB rule, extended); English only; duplicates by EID, DOI and normalised title; 2027 (in press) coded as 2026; four five-year periods; first-author country and region, collaboration type, and setting.")
code(body("s01_prepare.py"))
md("## 2. Sentence embeddings\nPrimary: all-mpnet-base-v2. Sensitivity: BAAI/bge-base-en-v1.5 and allenai/specter2_base. Embeddings are saved and reused.")
code(body("s02_embed.py"))
md("## 3. Tuning grid\n`n_neighbors` {5, 10, 15} × `min_cluster_size` {5, 6, 8, 10} × `min_samples` {2, 3, 5}. Composite = z(NPMI) + z(C_v) + z(diversity) − z(outlier share), among runs with 5–15 topics and ≤ 40% outliers.")
code(body("s03_grid.py"))
md("## 4. Selection of the final configuration\nThe five highest-composite configurations are refitted with ten UMAP seeds; the one with the highest mean pairwise ARI and a median of 6–12 topics is selected.")
code(body("s04_candidates.py"))
md("## 5. Final model\nThe configuration selected in step 4 is used (`n_neighbors=15, min_cluster_size=6, min_samples=2`). The medoid seed (highest mean ARI with the other nine runs) is used. Outliers are reassigned with `reduce_outliers(strategy='embeddings', threshold=0.4)`, then representations are refreshed (c-TF-IDF with BM25, KeyBERTInspired, MMR).")
code(body("s05_fit.py"))
md("## 6. Topic labels for the 10-topic solution (LLM draft)\nDrafted by Claude (Anthropic) from each topic's top terms and its five most representative abstracts.")
code(open("labels_k10.py").read())
md("## 7. Analyses of the 10-topic solution\nTopics over time (RQ4), per-class analyses (RQ1–RQ2), growth indicators (RQ5) and figures. These outputs are archived in `k10_initial/` by step 9.")
code(body("s06_analyses.py"))
md("## 8. Validation of the 10-topic solution: seed stability and embedding sensitivity")
code(body("s07_validation.py"))
md("## 9. Topic reduction to five topics (author's request)\nThe five topics recovered in at least 8 of 10 new seed runs (step 8) are retained. Each document of the other five topics is reassigned to the retained topic whose centroid is most similar to its embedding. Topic representations are then recomputed. The 10-topic outputs are archived in `k10_initial/`.")
code(body("s09_reduce.py"))
md("## 10. Topic labels for the five-topic solution (LLM draft, to be reviewed by the author)")
code(open("labels.py").read())
md("## 11. Analyses of the five-topic solution (final)")
code(body("s06_analyses.py"))
md("## 12. Validation of the five-topic solution\nRefitted runs (ten new seeds; BGE and SPECTER2 embeddings) are nested into the five topics by mapping each of their topics to the final topic with which it shares most documents.")
code(body("s07_validation.py"))
nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "/mnt/project-files/topic-modeling/bertopic/bertopic_dev_res_180.ipynb")
