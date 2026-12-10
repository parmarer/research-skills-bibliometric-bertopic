# Research skills development among teachers and academic staff: bibliometric and topic-modelling analysis

Data, code and outputs for a topic-based bibliometric study of 180 Scopus-indexed journal articles (2007–2026) on the research skills development of teachers and academic staff.

| Folder | Contents |
| --- | --- |
| `cri-screening.xlsx` | Eligibility criteria and screening workbook |
| `screening/` | Scopus export, screening decisions and the 180 included records |
| `bibliometric/` | RQ1–RQ2: performance indicators, collaboration networks, tables T0–T16, figures F1–F7 (`bibliometric_RQ1_RQ2.ipynb` / `.py`) |
| `topic-modeling/bertopic/` | RQ3–RQ5: BERTopic model (5 topics; 10-topic run in `k10_initial/`), document–topic assignments, validation, figures |
| `topic-modeling/lda/` | LDA (K = 4) model and outputs |
| `topic-modeling/comparison/` | LDA–BERTopic comparison |
| `manuscript/` | Manuscript build scripts and figures: 5-topic version, 10-topic version (`k10/`) and the Chen et al. (2020)-style version (`template-CompEd/`) |

Figures use the ChulaCharasNew font (`bibliometric/fonts/`, `topic-modeling/fonts/`).

Topic numbering: the analysis files use 0-based topic ids; the manuscripts number topics from 1 (data topic 0 = K1/T1).

Note: the Scopus export is subject to Elsevier's terms of use; keep this repository private unless the raw records are removed.
