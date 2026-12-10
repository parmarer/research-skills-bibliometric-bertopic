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
Adapted from the CPB notebooks (`topmo_BERT_dev_res.ipynb`, `Research_Skills_EDA_Biblio_TopMo.ipynb`) for the 179 records retained at screening (re-run 10 December 2026; the 180-record version is archived in `topic-modeling/bertopic_archive_n180/`). The notebook was executed top to bottom on 10 December 2026 (see the note at the end); all outputs are in the `bertopic` folder.

**Changes from the CPB BERTopic notebook.** (1) Documents are title + abstract + author keywords, not titles only. (2) The embedding model reads natural text, so stop-word removal and lemmatisation are applied only to topic representations, not to the embedded text. (3) UMAP and HDBSCAN are tuned for the corpus through a 36-configuration grid. (4) Outliers are reassigned by embedding similarity. (5) Topics over time, per-class analyses, growth indicators, seed stability and embedding sensitivity are added.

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
md("## 5. Final model\nRe-run on 179 records (10 December 2026, after record 764 was excluded at screening). The configuration selected on 180 records is kept fixed (`n_neighbors=15, min_cluster_size=6, min_samples=2`; `selected_config.json`); a full re-tuning on 179 records would select (5, 10, 2), saved in `selected_config_retuned_n179.json`. The medoid seed is used. Outliers are reassigned with `reduce_outliers(strategy='embeddings', threshold=0.4)`, then representations are refreshed (c-TF-IDF with BM25, KeyBERTInspired, MMR). The result has nine topics.")
code(body("s05_fit.py"))
md("Labels of the nine topics, used by the validation and analyses below. They follow the matched 10-topic labels of the 180-record run; T0 merges former T6 and T7.")
code(open("labels_k9.py").read())
md("## 6. Validation of the nine-topic solution: seed stability and embedding sensitivity (no nesting)")
code('os.environ["BT_LEVEL"] = "full"\n' + body("s07_validation.py").replace('if os.environ.get("BT_LEVEL") == "full":\n    from labels_k9 import SHORT\nelse:\n    from labels import SHORT\n', ""))
md("## 7. Topic reduction to five topics\nThe five retained topics are those that correspond, by document overlap, to the five topics retained in the 180-record run (former T0, T1, T3, T4, T5). On 179 records the >= 8/10 recovery rule alone would retain language teachers' research engagement instead of practitioner research and supervision (7/10), so the correspondence keeps the five-topic structure and labels comparable. Documents of the other four topics are reassigned to the most similar retained centroid. The nine-topic outputs are archived in `k9_initial/`.")
code(body("s09_reduce.py"))
md("## 8. Analyses of the nine-topic solution")
code(body("s06_k9.py").replace("from labels_k9 import LABELS, SHORT\n", ""))
code("""# Show the figures saved by the cell above
import glob
from IPython.display import Image, display
for p in sorted(glob.glob(f"{FIG}/*.png")):
    print(p.split("/")[-1]); display(Image(p, width=700))""")
md("## 9. Topic labels for the five-topic solution (LLM draft; author-reviewed labels in AUTHOR, 10 December 2026)")
code(open("labels.py").read())
md("## 10. Analyses of the five-topic solution (final)")
code(body("s06_analyses.py"))
code("""# Show the figures saved by the cell above
import glob
from IPython.display import Image, display
for p in sorted(glob.glob(f"{FIG}/*.png")):
    print(p.split("/")[-1]); display(Image(p, width=700))""")
md("## 11. Validation of the five-topic solution\nRefitted runs (ten new seeds; BGE and SPECTER2 embeddings) are nested into the five topics by mapping each of their topics to the final topic with which it shares most documents.")
code('os.environ["BT_LEVEL"] = "k5"\n' + body("s07_validation.py").replace('if os.environ.get("BT_LEVEL") == "full":\n    from labels_k9 import SHORT\nelse:\n    from labels import SHORT\n', ""))
nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
import sys
nbf.write(nb, sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/topic-modeling/bertopic/bertopic_dev_res_179.ipynb")
