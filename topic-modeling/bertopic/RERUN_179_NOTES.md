# BERTopic re-run on 179 records (10 December 2026)

Record 764 (2014, Springer book-series chapter) was excluded at screening, criterion 5. Periods: P1 2007-2011 n=20, P2 2012-2016 n=26, P3 2017-2021 n=32, P4 2022-2026 n=101. All 180-record outputs are archived in `topic-modeling/bertopic_archive_n180/`. GitHub commit ca2a454.

## Method changes
- Corpus, the three embeddings and the 36-configuration grid were recomputed.
- The 180-record configuration (n_neighbors 15, min_cluster_size 6, min_samples 2) was kept fixed. Re-tuning on 179 records would select (5, 10, 2), with 3-9 topics across seeds (`selected_config_retuned_n179.json`).
- The medoid seed is 5. HDBSCAN left 10 outliers (5.6%), and all were reassigned with threshold 0.4.
- The full model has **9 topics** (former T6 and T7 merged). Its ARI with the 180-record 10-topic model is 0.77.
- Nine-topic seed stability: ARI 0.69, NMI 0.82. Topics recovered in at least 8/10 runs: faculty 9, measuring 8, action research 10, language teachers 9, digital 10. The other four topics were recovered 7/10.
- Reduction to five topics. The retained topics were fixed to those that correspond to the five retained in the 180-record run. Applied alone, the 8/10 rule would swap practitioner research (7/10) for language teachers (9/10). Documents of the other topics were reassigned to the nearest retained centroid.
- Agreement with the 180-record five-topic model: 171/179 documents (95.5%) keep their topic; ARI 0.88. The author-reviewed labels still hold.

## Five-topic results (data ids 0-4 = manuscript K1-K5)
| id | n | % | mean year | mean cites | P1 | P2 | P3 | P4 | change pp | IRR/decade (95% CI) | p | quadrant |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 44 | 24.6 | 2018.1 | 18.5 | 40.0 | 38.5 | 25.0 | 17.8 | -15.5 | 0.54 (0.33-0.87) | .012 | established, declining |
| 1 | 26 | 14.5 | 2022.3 | 5.3 | 5.0 | 7.7 | 9.4 | 19.8 | +12.1 | 2.54 (1.00-6.47) | .050 | emerging |
| 2 | 29 | 16.2 | 2022.2 | 5.1 | 0.0 | 15.4 | 9.4 | 21.8 | +12.8 | 2.35 (0.99-5.55) | .052 | established, growing |
| 3 | 63 | 35.2 | 2019.1 | 11.1 | 55.0 | 34.6 | 50.0 | 26.7 | -19.4 | 0.71 (0.47-1.09) | .115 | established, declining |
| 4 | 17 | 9.5 | 2022.9 | 6.9 | 0.0 | 3.8 | 6.2 | 13.9 | +10.0 | 3.64 (0.98-13.49) | .053 | emerging |

**Interpretation change.** The growth of topics 1 and 2 is no longer below .05; before, it was .042 and .031. Describe topics 1, 2 and 4 as rising, with marginally significant growth. Every trend keeps its direction.

Quality: NPMI -0.069, C_v 0.427, diversity 0.94. Seed stability (nested): ARI 0.60 (0.47-0.69), NMI 0.66. Recovery: 10/10 for topics 0, 1, 3 and 4; 8/10 for topic 2. Embedding sensitivity: ARI 0.28 (BGE) and 0.21 (SPECTER2).

## Files
- The five-topic outputs are in the bertopic folder root: topic_table.xlsx, topic_growth.csv, topic_share_by_period.csv, topics_per_class.xlsx, validation.xlsx and figures/.
- The nine-topic outputs (replacing k10_initial) are in `k9_initial/`. Their labels are in `scripts/labels_k9.py`, where T0 is "System-level research capacity building in teacher education and a research-rich teaching profession". OLD_K10 there maps each topic to the former 10-topic ids.
- `k9_to_k5_mapping.csv` replaces k10_to_k5_mapping.csv.
- The notebook is `bertopic_dev_res_179.ipynb`. Its cells are not executed; all outputs are in this folder.
