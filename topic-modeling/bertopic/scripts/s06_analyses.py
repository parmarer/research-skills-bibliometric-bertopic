# Step 6. Topics over time (RQ4), per-class analyses (RQ1-RQ2), growth indicators (RQ5), figures
import warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import statsmodels.api as sm
# ---- Author's font (ChulaCharasNew Regular) for all figures --------------------------------
import base64, os
from matplotlib import font_manager
FONT_FILE = "/mnt/project-files/topic-modeling/fonts/ChulaCharasNewReg.ttf"
if not os.path.exists(FONT_FILE): FONT_FILE = "ChulaCharasNewReg.ttf"          # Colab: upload the font file
font_manager.fontManager.addfont(FONT_FILE)
FONT = font_manager.FontProperties(fname=FONT_FILE).get_name()                  # "ChulaCharasNew"
plt.rcParams.update({"font.family": FONT, "font.size": 11, "axes.titlesize": 12, "axes.unicode_minus": False})
_FONT_B64 = base64.b64encode(open(FONT_FILE, "rb").read()).decode()
def save_plotly(fig, path):
    """Write a Plotly figure in the author's font; the font is embedded in the HTML so it renders anywhere."""
    fig.update_layout(font_family=FONT, title_font_family=FONT, hoverlabel_font_family=FONT)
    html = fig.to_html(include_plotlyjs=True, full_html=True)
    css = f"<style>@font-face{{font-family:'{FONT}';src:url(data:font/ttf;base64,{_FONT_B64}) format('truetype');}}</style>"
    open(path, "w", encoding="utf-8").write(html.replace("<head>", "<head>" + css, 1))
from bertopic import BERTopic
from btcommon import *; import btcommon
from labels import LABELS, SHORT, AUTHOR

FIG = f"{OUT}/figures"; import os; os.makedirs(FIG, exist_ok=True)
df = pd.read_csv(f"{OUT}/doc_topics.csv")
corp = pd.read_csv(f"{OUT}/corpus_clean.csv")
docs = corp.text_embed.map(repr_text).tolist(); set_vocabulary(docs)
model = BERTopic.load(f"{OUT}/model")
T = sorted(df.topic.unique()); K = len(T)
df["label"] = df.topic.map(SHORT); df["label_author"] = df.topic.map(AUTHOR)

# ---------- Topic table with labels -------------------------------------------
tt = pd.read_csv(f"{OUT}/topic_table_raw.csv")
tt.insert(1, "Label (LLM draft)", tt.Topic.map(lambda t: LABELS[t][0]))
tt.insert(2, "Short label", tt.Topic.map(SHORT))
tt.insert(3, "Description (LLM draft)", tt.Topic.map(lambda t: LABELS[t][1]))
tt["Author-reviewed label"] = tt.Topic.map(AUTHOR)
tt["Reviewer note"] = tt.Topic.map(lambda t: "Revised by author, 10 Dec 2026" if AUTHOR[t] != LABELS[t][0] else "Draft accepted by author, 10 Dec 2026")

# ---------- RQ4: period shares and dynamic topic terms -------------------------
periods = sorted(df.Period.unique())
cnt = pd.crosstab(df.topic, df.Period).reindex(columns=periods)
share = (cnt / cnt.sum() * 100).round(1)
start = {p: int(p.split()[1][:4]) for p in periods}
tot = model.topics_over_time(docs, df.Period.map(start).tolist(), global_tuning=True, evolution_tuning=True)
tot["Period"] = tot.Timestamp.map({v: k for k, v in start.items()})
tot = tot[tot.Topic != -1][["Topic", "Period", "Frequency", "Words"]]

# ---------- RQ5: growth indicators --------------------------------------------
years = np.arange(2007, 2027)
annual = pd.crosstab(df.Year_model, df.topic).reindex(years, fill_value=0)
total = annual.sum(axis=1)
g = []
for t in T:
    early = df[df.Period != "P4 2022-2026"]; late = df[df.Period == "P4 2022-2026"]
    sh_e = 100 * (early.topic == t).mean(); sh_l = 100 * (late.topic == t).mean()
    X = sm.add_constant((years - 2016.5) / 10)
    fit = sm.GLM(annual[t].values, X, family=sm.families.Poisson(), offset=np.log(total.clip(lower=1).values)).fit()
    b, se = fit.params[1], fit.bse[1]
    g.append(dict(Topic=t, label=SHORT[t], n=int((df.topic == t).sum()), prevalence_pct=round(100 * (df.topic == t).mean(), 1),
                  share_2007_2021=round(sh_e, 1), share_2022_2026=round(sh_l, 1), share_change_pp=round(sh_l - sh_e, 1),
                  mean_year=round(df.loc[df.topic == t, "Year_model"].mean(), 1),
                  IRR_per_decade=round(np.exp(b), 2), IRR_CI95=f"{np.exp(b-1.96*se):.2f}-{np.exp(b+1.96*se):.2f}",
                  p_value=round(fit.pvalues[1], 4)))
growth = pd.DataFrame(g)
med_p, med_g = growth.prevalence_pct.median(), growth.share_change_pp.median()
def quad(r):
    hi_p, hi_g = r.prevalence_pct >= med_p, r.share_change_pp >= med_g
    return {(True, True): "Established and growing", (False, True): "Emerging",
            (True, False): "Established, declining share", (False, False): "Niche or declining"}[(hi_p, hi_g)]
growth["quadrant"] = growth.apply(quad, axis=1)
growth = growth.sort_values("share_change_pp", ascending=False)

# ---------- RQ1-RQ2: per-class --------------------------------------------------
def xtab(col, min_n=8):
    c = pd.crosstab(df[col], df.label)
    keep = c.sum(axis=1) >= min_n
    c = pd.concat([c[keep], pd.DataFrame([c[~keep].sum()], index=["Other (<%d docs)" % min_n])]) if (~keep).any() else c
    return c
reg = xtab("Region_first"); cty = xtab("Country_first"); sett = xtab("Setting", 1); coll = xtab("Collaboration", 1)
tpc = model.topics_per_class(docs, classes=df.Setting.tolist())
tpc = tpc[tpc.Topic != -1][["Topic", "Class", "Frequency", "Words"]]

# ---------- Figures ---------------------------------------------------------------
cols = plt.cm.tab10(np.arange(10))
# F1 prevalence
o = growth.sort_values("n")
plt.figure(figsize=(8, 5)); plt.barh(o.label, o.n, color=[cols[t] for t in o.Topic])
for y, (n, p) in enumerate(zip(o.n, o.prevalence_pct)): plt.text(n + .3, y, f"{n} ({p}%)", va="center", fontsize=8)
plt.xlim(0, o.n.max() * 1.2); plt.xlabel("Documents"); plt.title(f"Topic prevalence (N = {len(df)})"); plt.tight_layout(); plt.savefig(f"{FIG}/F1_topic_prevalence.png", dpi=200); plt.close()
# F2 share by period (small multiples)
fig, axs = plt.subplots(1, K, figsize=(3 * K, 3.4), sharey=True, squeeze=False)
xl = [p.split()[1] for p in periods]
for ax, t in zip(axs.ravel(), T):
    ax.plot(xl, share.loc[t].values, marker="o", color=cols[t]); ax.set_title(SHORT[t], fontsize=8.5)
    ax.tick_params(axis="x", labelsize=7, rotation=30); ax.grid(alpha=.3)
axs[0, 0].set_ylabel("% of period's documents")
fig.suptitle("Topic share by period (" + ", ".join(f"{p.split()[0]} n={int(cnt[p].sum())}" for p in periods) + ")"); fig.tight_layout(); fig.savefig(f"{FIG}/F2_topic_share_by_period.png", dpi=200); plt.close()
# F3 quadrant
plt.figure(figsize=(8, 6))
for _, r in growth.iterrows():
    plt.scatter(r.prevalence_pct, r.share_change_pp, s=r.n * 12, color=cols[r.Topic], alpha=.8)
    dup = ((growth.prevalence_pct == r.prevalence_pct) & (growth.share_change_pp == r.share_change_pp) & (growth.Topic < r.Topic)).any()
    right = r.prevalence_pct > 0.6 * growth.prevalence_pct.max()
    rad = np.sqrt(r.n * 12 / np.pi) + 4          # marker radius in points, plus a gap
    MAN = {1: ((-rad, 0), "right")}   # 179-record run: K1 and K2 lie close together
    xy, ha = MAN.get(r.Topic, ((-rad if right else rad, -14 if dup else 0), "right" if right else "left"))
    plt.annotate(r.label, (r.prevalence_pct, r.share_change_pp), fontsize=9, xytext=xy,
                 textcoords="offset points", ha=ha, va="center",
                 bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
plt.axvline(med_p, ls="--", c="grey", lw=.8); plt.axhline(med_g, ls="--", c="grey", lw=.8)
plt.margins(x=0.12, y=0.12); plt.xlim(left=0)
plt.xlabel("Prevalence (% of all documents)"); plt.ylabel("Change in share, 2022-2026 vs 2007-2021 (percentage points)")
plt.title("Topic prevalence and growth (dashed lines: medians)"); plt.tight_layout(); plt.savefig(f"{FIG}/F3_prevalence_growth_quadrant.png", dpi=200); plt.close()
# F4 region heatmap (row %)
rp = (reg.div(reg.sum(axis=1), axis=0) * 100).round(0)
plt.figure(figsize=(3 + 1.3 * K, 4.5)); plt.imshow(rp.values, cmap="Blues", aspect="auto")
plt.xticks(range(rp.shape[1]), rp.columns, rotation=40, ha="right", fontsize=8); plt.yticks(range(rp.shape[0]), [f"{i} (n={reg.loc[i].sum()})" for i in rp.index], fontsize=8)
for i in range(rp.shape[0]):
    for j in range(rp.shape[1]): plt.text(j, i, int(rp.values[i, j]), ha="center", va="center", fontsize=8, color="white" if rp.values[i, j] > 55 else "black")
plt.colorbar(label="% of region's documents"); plt.title("Topic distribution by region of first author"); plt.tight_layout(); plt.savefig(f"{FIG}/F4_topics_by_region.png", dpi=200); plt.close()
# Interactive BERTopic visualisations
E = np.load(f"{OUT}/embeddings/embeddings_mpnet.npy")
model.set_topic_labels({t: SHORT[t] for t in T})
save_plotly(model.visualize_documents(df.Title.tolist(), embeddings=E, custom_labels=True, hide_annotations=False), f"{FIG}/I1_documents_map.html")
save_plotly(model.visualize_hierarchy(custom_labels=True), f"{FIG}/I2_topic_hierarchy.html")
save_plotly(model.visualize_barchart(top_n_topics=K, n_words=10, custom_labels=True, width=360, height=420), f"{FIG}/I3_topic_terms_barchart.html")
save_plotly(model.visualize_heatmap(custom_labels=True), f"{FIG}/I4_topic_similarity_heatmap.html")
save_plotly(model.visualize_topics_over_time(model.topics_over_time(docs, df.Period.map(start).tolist()), custom_labels=True), f"{FIG}/I5_topics_over_time.html")

# ---------- Save --------------------------------------------------------------------
reps = pd.read_csv(f"{OUT}/representative_docs.csv")
with pd.ExcelWriter(f"{OUT}/topic_table.xlsx") as xw:
    tt.to_excel(xw, sheet_name="Topics", index=False)
    reps.to_excel(xw, sheet_name="Representative docs", index=False)
    df[["doc_id", "Title", "Year", "Period", "Country_first", "Region_first", "Setting", "Collaboration", "Cited by", "topic_raw", "topic", "label", "label_author"]].to_excel(xw, sheet_name="Document topics", index=False)
growth.to_csv(f"{OUT}/topic_growth.csv", index=False)
cnt.to_csv(f"{OUT}/topic_counts_by_period.csv"); share.to_csv(f"{OUT}/topic_share_by_period.csv")
tot.to_csv(f"{OUT}/topics_over_time_terms.csv", index=False)
with pd.ExcelWriter(f"{OUT}/topics_per_class.xlsx") as xw:
    for n, x in [("Region", reg), ("Country", cty), ("Setting", sett), ("Collaboration", coll)]: x.to_excel(xw, sheet_name=n)
    tpc.to_excel(xw, sheet_name="Setting terms", index=False)
pd.set_option("display.width", 250)
print(share.rename(index=SHORT).to_string()); print(growth.to_string())
print(reg.to_string()); print(sett.to_string()); print(coll.to_string())
print(tot.groupby("Topic").apply(lambda x: " || ".join(f"{p.split()[0]}: {w}" for p, w in zip(x.Period, x.Words))).to_string())
