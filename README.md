# Research skills development among teachers and academic staff: bibliometric and topic-modelling analysis

Data, code and outputs for a topic-based bibliometric study of 179 Scopus-indexed journal articles (2007–2026) on the research skills development of teachers and academic staff.

> การวิเคราะห์นี้ส่วนหนึ่งของงานในรายวิชา Educational Data Mining Research และ Research Synthesis Methodology (1/2569) เท่านั้น
>
> (This analysis is solely part of the coursework for Educational Data Mining Research and Research Synthesis Methodology, semester 1/2569.)

| Folder | Contents |
| --- | --- |
| `cri-screening.xlsx` | Eligibility criteria and screening workbook |
| `screening/` | Scopus export, screening decisions and the 179 included records (one book chapter indexed as an article was excluded under criterion 5) |
| `bibliometric/` | RQ1–RQ2: performance indicators, collaboration networks, tables T0–T16, figures F1–F7 (`bibliometric_RQ1_RQ2.ipynb` / `.py`) |
| `topic-modeling/bertopic/` | RQ3–RQ5: BERTopic model on 179 records (5 topics; 9-topic run in `k9_initial/`; see `RERUN_179_NOTES.md`), document–topic assignments, validation, figures |
| `topic-modeling/bertopic_archive_n180/` | Earlier BERTopic outputs on 180 records (including the 10-topic run) |
| `topic-modeling/lda/` | LDA (K = 4) model and outputs |
| `topic-modeling/comparison/` | LDA–BERTopic comparison |

Figures use the ChulaCharasNew font (`bibliometric/fonts/`, `topic-modeling/fonts/`).

Topic numbering: the analysis files use 0-based topic ids; the manuscripts number topics from 1 (data topic 0 = K1/T1). Manuscripts are not included in this repository.

Note: the Scopus records are included for reproducibility; their use is subject to Elsevier's terms of use.
