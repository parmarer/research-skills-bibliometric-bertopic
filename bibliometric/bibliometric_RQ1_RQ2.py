# %% [markdown]
# # Bibliometric Analysis for RQ1 and RQ2
# **Corpus:** 179 Scopus journal articles included after title/abstract screening (2007–2027).
#
# * **RQ1.** Which countries/regions and institutions were major contributors to teachers' research skills development?
# * **RQ2.** What were the scientific collaborations among major contributors like?
#
# The code extends the bibliometric section of the CPB notebook *Research_Skills_EDA_Biblio_TopMo*
# (sections 4.3, 4.6, 5.1–5.4.3): the same pandas/networkx approach is retained, with three methodological
# additions: (a) harmonised institution names, (b) single-country (SCP) versus multiple-country (MCP)
# publications by the corresponding author's country, following the bibliometrix convention, and
# (c) VOSviewer-style co-authorship networks with total link strength and Louvain clusters.
# Period bins are shared with the LDA and BERTopic analyses (the single 2027 in-press record is coded as 2026).

# %%
# ============================================================
# 0. PACKAGES, PATHS AND FIGURE STYLE
# ============================================================
import re
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations

import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D

BASE = Path("/mnt/project-files")
DATA = BASE / "screening" / "scopus-res-dev_included.csv"
OUT = BASE / "bibliometric"
TAB = OUT / "tables"; FIG = OUT / "figures"; NET = OUT / "networks"
for p in (TAB, FIG, NET):
    p.mkdir(parents=True, exist_ok=True)

# Font requested by PKK: ChulaCharasNew Regular
FONT_PATH = OUT / "fonts" / "ChulaCharasNewReg.ttf"
fm.fontManager.addfont(str(FONT_PATH))
FONT_NAME = fm.FontProperties(fname=str(FONT_PATH)).get_name()
plt.rcParams.update({
    "font.family": FONT_NAME,
    "font.size": 13,
    "axes.titlesize": 16,
    "axes.labelsize": 14,
    "axes.edgecolor": "#666666",
    "axes.labelcolor": "#191919",
    "xtick.color": "#666666",
    "ytick.color": "#191919",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "figure.dpi": 110,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})
print("Figure font:", FONT_NAME)

# Validated categorical palette (fixed order; never cycled) and one sequential hue
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
OTHER = "#b3b3b3"
BLUE = "#257de0"; BLUE_DARK = "#0f4a96"; BLUE_LIGHT = "#9dc8f7"
TEXT2 = "#666666"

def savefig(fig, name):
    fig.savefig(FIG / f"{name}.png", facecolor="white")
    plt.show()
    plt.close(fig)

# %%
# ============================================================
# 1. DATA (same preparation steps as the CPB notebook)
# ============================================================
df = pd.read_csv(DATA, low_memory=False)
df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype(int)
df["Cited by"] = pd.to_numeric(df["Cited by"], errors="coerce").fillna(0).astype(int)
df = df.reset_index(drop=True)
df["doc_id"] = np.arange(1, len(df) + 1)

# Year used for period analysis: the one 2027 (in-press) record is coded as 2026
df["Year_coded"] = df["Year"].clip(upper=2026)
PERIODS = [(2007, 2011), (2012, 2016), (2017, 2021), (2022, 2026)]
def period_of(y):
    for a, b in PERIODS:
        if a <= y <= b:
            return f"{a}–{b}"
df["Period"] = df["Year_coded"].apply(period_of)
PERIOD_ORDER = [f"{a}–{b}" for a, b in PERIODS]

print("Documents:", len(df))
print("Year range:", df["Year"].min(), "-", df["Year"].max())
print("Documents per period:", df["Period"].value_counts().reindex(PERIOD_ORDER).to_dict())
print("Missing Affiliations:", df["Affiliations"].isna().sum())

# %%
# ============================================================
# 2. AFFILIATION PARSING: COUNTRY AND INSTITUTION
# ============================================================
# Country = last comma-separated element of each Scopus affiliation (CPB notebook, cell 5.4).
# Institution = the parent organisation named in the affiliation, found by rule and then
# harmonised with a manual dictionary (variant spellings, departments, acronyms, mergers).

COUNTRY_FIX = {"Cape-Peninsula University of Technology": "South Africa"}

# Affiliation strings that name more than one organisation, or that the rule mis-reads
AFF_OVERRIDE = {
    "Baishev University, Kh. Dosmukhamedov Atyrau University, Kazakhstan":
        ["Baishev University", "Kh. Dosmukhamedov Atyrau University"],
    "Kh. Dosmukhamedov Atyrau University, Baishev University, Kazakhstan":
        ["Kh. Dosmukhamedov Atyrau University", "Baishev University"],
    "CIDMA, University of Aveiro, Portugal CI&DEI, Polytechnic University of Leiria, Portugal ESECS, Polytechnic University of Leiria, Portugal":
        ["University of Aveiro", "Polytechnic University of Leiria"],
    "CIDMA, University of Aveiro, Portugal ESECS, Polytechnic University of Leiria, Portugal":
        ["University of Aveiro", "Polytechnic University of Leiria"],
    "Department of Teaching and Learning, The MOFET Institute, David Yellin Academic College of Education, Jerusalem, Israel":
        ["MOFET Institute", "David Yellin Academic College of Education"],
    "The MOFET Institute in Tel-Aviv-Yafo, Israel, and David Yellin Academic Collage of Education in Jerusalem, Israel":
        ["MOFET Institute", "David Yellin Academic College of Education"],
    "The MOFET Institute, the Kibbutzim College of Education, Tel Aviv University, Tel Aviv-Yafo, Israel":
        ["MOFET Institute", "Kibbutzim College of Education, Technology and the Arts"],
    "The Kibbutzim College of Education, Technology and the Arts, Tel Aviv University, Tel Aviv, Israel":
        ["Kibbutzim College of Education, Technology and the Arts"],
    "School of Education, Centro Universitário Euro-Americano, Brasília, Brazil":
        ["Centro Universitário Euro-Americano"],
    "Bath, United Kingdom": ["Unspecified organisation (Bath, UK)"],
}

INST_FIX = {
    "A.D. Henderson University School and FAU High School": "Florida Atlantic University",
    "Aktobe Regional University named after K. Zhubanov": "K. Zhubanov Aktobe Regional University",
    "Amsterdam University of Applied Sciences (AUAS)": "Amsterdam University of Applied Sciences",
    "Battambang Teacher Education College (BTEC)": "Battambang Teacher Education College",
    "Branch of the Center of Pedagogical Excellence of the Autonomous Organization of Education Nazarbayev Intellectual Schools in Uralsk": "Nazarbayev Intellectual Schools",
    "Nazarbayev Intellectual Schools (NIS)": "Nazarbayev Intellectual Schools",
    "Bureau of Curriculum and Development": "Department of Education (Philippines)",
    "Curtin Elementary School Curtin": "Curtin Elementary School (Philippines)",
    "Docente Titular en la Universidad Católica de Cuenca": "Universidad Católica de Cuenca",
    "Docente en la Universidad Católica de Cuenca": "Universidad Católica de Cuenca",
    "Docente en la Universidad Católica de Cuenca sede Principal": "Universidad Católica de Cuenca",
    "ETH Zuerich": "ETH Zurich",
    "Eberhard Karls University Tuebingen": "University of Tübingen",
    "Education Universitas Jambi": "Universitas Jambi",
    "Emory School of Medicine": "Emory University",
    "Faculty of Education Sciences of the University of Malaga (UMA)": "University of Málaga",
    "University of Malaga (UMA)": "University of Málaga",
    "Universidad de Málaga": "University of Málaga",
    "Faculty of Management and Economics Sultan Idris Education University": "Sultan Idris Education University",
    "Georgetown University Hospital": "Georgetown University",
    "Harbor-UCLA Department of Emergency Medicine": "University of California, Los Angeles",
    "University of California-Los Angeles (UCLA)": "University of California, Los Angeles",
    "Harvard Medical School": "Harvard University",
    "Humanist Institute for Co-operation with Developing Countries (Hivos)": "Hivos",
    "Institute of Education": "University College London",
    "University of London": "University College London",
    "Isabela State University – Cauayan Campus": "Isabela State University",
    "Kazan (Volga region) Federal University": "Kazan Federal University",
    "Technical College at Kazan National Research Technical University named after A. N. Tupolev": "Kazan National Research Technical University named after A. N. Tupolev",
    "Keele University School of Nursing and Midwifery": "Keele University",
    "Lucerne University of Applied Sciences and Arts LUASA": "Lucerne University of Applied Sciences and Arts",
    "Norwegian University of Science and Technology (NTNU)": "Norwegian University of Science and Technology",
    "Queensland University Of Technology": "Queensland University of Technology",
    "University of Technology": "Queensland University of Technology",
    "National Institute of Technology": "National Institute of Technology Tiruchirappalli",
    "Qatar University Young Scientists Center (QUYSC)": "Qatar University",
    "Queen's University": "Queen's University Belfast",
    "Research and Evaluation in Nigeria (EDOREN)": "Education Data, Research and Evaluation in Nigeria (EDOREN)",
    "SIEQ-Departamento de Procesos y Tecnología": "Universidad Autónoma Metropolitana",
    "SIEQ-Facultad de Química": "Universidad Nacional Autónoma de México",
    "The University of East London": "University of East London",
    "The University of Manchester": "University of Manchester",
    "The University of Melbourne": "University of Melbourne",
    "The University of Newcastle": "University of Newcastle (Australia)",
    "The University of Alabama": "University of Alabama",
    "Universidad Autónoma de Madrid (UAM)": "Universidad Autónoma de Madrid",
    "Universitas Indraprasta PGRI Jakarta": "Universitas Indraprasta PGRI",
    "Universiti Teknologi MARA (UITM)": "Universiti Teknologi MARA",
    "University of Almería (UAL)": "University of Almería",
    "University of Bisha Bisha": "University of Bisha",
    "University of Jaen": "University of Jaén",
    "University of Leuven": "KU Leuven",
    "University of North Carolina School of Medicine": "University of North Carolina at Chapel Hill",
    "University of Arizona Cancer Center": "University of Arizona",
    "University of Social Sciences and Humanities": "Vietnam National University Ho Chi Minh City",
    "University of Wales Swansea": "Swansea University",
    "University of Western Sydney": "Western Sydney University",
    "University of the Philippines-Diliman": "University of the Philippines",
    "and David Yellin Academic Collage of Education in Jerusalem": "David Yellin Academic College of Education",
    "the Catholic University of Health and Allied Sciences": "Catholic University of Health and Allied Sciences",
    "the Muhimbili University of Health and Allied Sciences": "Muhimbili University of Health and Allied Sciences",
    "Çukurova University": "Cukurova University",
    "Kahramanmaras Sütçü Imam University": "Kahramanmaras Sutcu Imam University",
}

PRIORITY = [
    r"Universit|Universidad|Universitas|Universiti",
    r"\bCollege\b|\bCollage\b|Polytechnic|Politécnica|\bETH\b|Escuela de Posgrado|Weizmann Institute|"
    r"Institute of Technology|Medical School|School of Medicine|Mayo Clinic",
    r"\bInstitute\b|\bAcademy\b|\bMinistry\b|\bCouncil\b|Association|Bureau|Society|Intellectual Schools|"
    r"Center|Centre|Hivos|EDOREN|Journal|Consultant|School",
]
SUBUNIT = re.compile(r"^(Department|Dept|Division|Faculty|School of (?!Medicine)|Office|Programme|Program|"
                     r"Laboratory|Research Group|Grupo|Library|Pure Sciences|Pharmacology|Librarian|"
                     r"Medical Education|Educational Technology Program|English Language Education|Math Education)", re.I)

def parse_affiliation(aff):
    """Return (list_of_institutions, country) for one Scopus affiliation string."""
    aff = aff.strip()
    parts = [p.strip() for p in aff.split(",")]
    country = parts[-1] if len(parts) > 1 else ""
    country = COUNTRY_FIX.get(aff, country)
    if aff in AFF_OVERRIDE:
        return AFF_OVERRIDE[aff], country
    body = parts[:-1] if len(parts) > 1 else parts
    inst = None
    for pat in PRIORITY:                       # prefer an organisation-level element
        inst = next((p for p in body if re.search(pat, p) and not SUBUNIT.match(p)), None)
        if inst: break
    if inst is None:
        for pat in PRIORITY:
            inst = next((p for p in body if re.search(pat, p)), None)
            if inst: break
    inst = inst or body[0]
    return [INST_FIX.get(inst, inst)], country

rows = []
for _, r in df.iterrows():
    for aff in str(r["Affiliations"]).split(";"):
        if aff.strip():
            insts, ctry = parse_affiliation(aff)
            for inst in insts:
                rows.append({"doc_id": r["doc_id"], "Affiliation": aff.strip(),
                             "Institution": inst, "Country": ctry})
aff_long = pd.DataFrame(rows)
aff_long.to_csv(TAB / "affiliation_parsing_log.csv", index=False)
print("Affiliation entries parsed:", aff_long["Affiliation"].nunique(),
      "| harmonised institutions:", aff_long["Institution"].nunique(),
      "| countries:", aff_long["Country"].nunique())

# %%
# Region (UN M49 sub-region, condensed) for the "countries/regions" wording of RQ1
REGION = {
    "United Kingdom": "Northern Europe", "Norway": "Northern Europe", "Sweden": "Northern Europe",
    "Finland": "Northern Europe", "Denmark": "Northern Europe", "Ireland": "Northern Europe",
    "Latvia": "Northern Europe",
    "Netherlands": "Western Europe", "Germany": "Western Europe", "Switzerland": "Western Europe",
    "Austria": "Western Europe", "France": "Western Europe", "Belgium": "Western Europe",
    "Spain": "Southern Europe", "Portugal": "Southern Europe", "Greece": "Southern Europe",
    "Italy": "Southern Europe",
    "Russian Federation": "Eastern Europe", "Ukraine": "Eastern Europe", "Poland": "Eastern Europe",
    "United States": "Northern America", "Canada": "Northern America",
    "Mexico": "Latin America & Caribbean", "Ecuador": "Latin America & Caribbean",
    "Peru": "Latin America & Caribbean", "Chile": "Latin America & Caribbean",
    "Brazil": "Latin America & Caribbean", "Venezuela": "Latin America & Caribbean",
    "Australia": "Oceania", "New Zealand": "Oceania",
    "China": "Eastern Asia", "Taiwan": "Eastern Asia", "Japan": "Eastern Asia", "South Korea": "Eastern Asia",
    "Philippines": "South-eastern Asia", "Indonesia": "South-eastern Asia", "Malaysia": "South-eastern Asia",
    "Viet Nam": "South-eastern Asia", "Thailand": "South-eastern Asia", "Cambodia": "South-eastern Asia",
    "Singapore": "South-eastern Asia",
    "Kazakhstan": "Central Asia",
    "India": "Southern Asia", "Iran": "Southern Asia", "Pakistan": "Southern Asia",
    "Saudi Arabia": "Western Asia", "Turkey": "Western Asia", "Israel": "Western Asia",
    "United Arab Emirates": "Western Asia", "Oman": "Western Asia", "Qatar": "Western Asia",
    "Jordan": "Western Asia",
    "Tanzania": "Sub-Saharan Africa", "South Africa": "Sub-Saharan Africa", "Nigeria": "Sub-Saharan Africa",
    "Zimbabwe": "Sub-Saharan Africa",
    "Egypt": "Northern Africa",
}
missing_region = sorted(set(aff_long["Country"]) - set(REGION))
assert not missing_region, missing_region

# Document-level sets
doc_countries = aff_long.groupby("doc_id")["Country"].apply(lambda s: sorted(set(s)))
doc_insts = aff_long.groupby("doc_id")["Institution"].apply(lambda s: sorted(set(s)))
df["Countries"] = df["doc_id"].map(doc_countries)
df["Institutions"] = df["doc_id"].map(doc_insts)
df["n_countries"] = df["Countries"].str.len()
df["n_institutions"] = df["Institutions"].str.len()

# %%
# Corresponding-author country (bibliometrix convention for SCP/MCP).
# Scopus "Correspondence Address": "<name>; <affiliation>; email: ...". Fallback: first author's first affiliation.
def corresponding_country(row):
    ca = row["Correspondence Address"]
    if isinstance(ca, str) and ca.strip():
        segs = [s.strip() for s in ca.split(";")]
        if len(segs) >= 2 and segs[1] and not segs[1].lower().startswith("email"):
            last = segs[1].split(",")[-1].strip()
            if last in REGION:
                return last, "Correspondence Address"
            for c in REGION:               # country may not be the last element (e.g., postcode after it)
                if re.search(rf"\b{re.escape(c)}\b", segs[1]):
                    return c, "Correspondence Address"
    first_aff = str(row["Affiliations"]).split(";")[0]
    return parse_affiliation(first_aff)[1], "First affiliation (fallback)"

ca = df.apply(corresponding_country, axis=1, result_type="expand")
df["CA_Country"], df["CA_source"] = ca[0], ca[1]
print(df["CA_source"].value_counts().to_dict())
# A document is MCP if its authors are affiliated with more than one country
df["Collab_country"] = np.where(df["n_countries"] > 1, "MCP", "SCP")

# %% [markdown]
# ## 3. Descriptive overview (main information)

# %%
df["n_authors"] = df["Authors"].fillna("").apply(lambda x: len([a for a in x.split(";") if a.strip()]))
multi = df["n_authors"] > 1

def h_index(c):
    c = sorted(c, reverse=True)
    return sum(1 for i, v in enumerate(c, 1) if v >= i)

authors_long = (df[["doc_id", "Author full names", "Cited by"]]
                .assign(Author=df["Author full names"].fillna("").str.split(";"))
                .explode("Author"))
authors_long["Author"] = authors_long["Author"].str.strip()
authors_long = authors_long[authors_long["Author"] != ""]

main_info = pd.DataFrame([
    ("Timespan", f"{df['Year'].min()}–{df['Year'].max()}"),
    ("Documents (journal articles)", len(df)),
    ("Sources (journals)", df["Source title"].nunique()),
    ("Annual growth rate 2007–2026 (%)",
     round(((df['Year_coded'].eq(2026).sum() / df['Year_coded'].eq(2007).sum()) ** (1 / 19) - 1) * 100, 2)
     if df['Year_coded'].eq(2007).sum() else "n/a"),
    ("Mean document age (years, ref. 2026)", round((2026 - df["Year_coded"]).mean(), 2)),
    ("Total citations", int(df["Cited by"].sum())),
    ("Mean citations per document", round(df["Cited by"].mean(), 2)),
    ("Median citations per document", float(df["Cited by"].median())),
    ("h-index of the corpus", h_index(df["Cited by"])),
    ("Authors (unique full names)", authors_long["Author"].nunique()),
    ("Author appearances", len(authors_long)),
    ("Single-authored documents", int((~multi).sum())),
    ("Mean authors per document", round(df["n_authors"].mean(), 2)),
    ("Collaboration index (authors of multi-authored docs / multi-authored docs)",
     round(df.loc[multi, "n_authors"].sum() / multi.sum(), 2)),
    ("Degree of collaboration (share of multi-authored docs)", round(multi.mean(), 3)),
    ("Countries", aff_long["Country"].nunique()),
    ("Institutions (harmonised)", aff_long["Institution"].nunique()),
    ("International co-authorship (% of documents, MCP)", round((df["Collab_country"] == "MCP").mean() * 100, 2)),
], columns=["Indicator", "Value"])
main_info.to_csv(TAB / "T0_main_information.csv", index=False)
display(main_info)

# %%
# Annual scientific production (CPB cell 4.3) with cumulative output
annual = (df["Year"].value_counts().reindex(range(df["Year"].min(), df["Year"].max() + 1), fill_value=0)
          .rename_axis("Year").reset_index(name="Documents"))
cites_y = df.groupby("Year")["Cited by"].sum()
annual["Citations"] = annual["Year"].map(cites_y).fillna(0).astype(int)
annual["Cumulative documents"] = annual["Documents"].cumsum()
annual.to_csv(TAB / "T1_annual_production.csv", index=False)
display(annual)

fig, ax = plt.subplots(figsize=(10, 4.8))
ax.bar(annual["Year"], annual["Documents"], color=BLUE, width=0.7)
for y, v in zip(annual["Year"], annual["Documents"]):
    if v >= 10:
        ax.text(y, v + 0.4, str(v), ha="center", va="bottom", fontsize=11, color="#191919")
ax.set_xticks(annual["Year"]); ax.set_xticklabels(annual["Year"], rotation=90)
ax.set_ylabel("Number of documents")
ax.set_title(f"Annual scientific production, 2007–2027 (n = {len(df)})", loc="left")
ax.text(0, -0.28, "Note. 2027 contains one article in press. Source: Scopus.", transform=ax.transAxes,
        fontsize=10, color=TEXT2)
ax.yaxis.grid(True, color="#e6e6e6"); ax.set_axisbelow(True)
savefig(fig, "F1_annual_production")

# %% [markdown]
# ## 4. RQ1 – Major contributing countries/regions and institutions

# %%
# 4.1 Country productivity and impact.
#   TP_full  = documents with at least one author from the country (full counting; CPB cell 5.4.1)
#   TP_frac  = fractional counting at document level (1 / number of countries on the paper)
#   SCP, MCP = by corresponding-author country (bibliometrix convention)
#   TC, CPP  = total citations and citations per paper (full counting); h = h-index within the corpus
cl = df[["doc_id", "Countries", "Cited by", "n_countries"]].explode("Countries").rename(columns={"Countries": "Country"})
cl["frac"] = 1 / cl["n_countries"]
country_tbl = cl.groupby("Country").agg(
    TP_full=("doc_id", "nunique"),
    TP_frac=("frac", "sum"),
    TC=("Cited by", "sum"),
    h_index=("Cited by", h_index),
)
country_tbl["CPP"] = country_tbl["TC"] / country_tbl["TP_full"]
country_tbl["Share_%"] = country_tbl["TP_full"] / len(df) * 100
ca_tab = pd.crosstab(df["CA_Country"], df["Collab_country"]).reindex(columns=["SCP", "MCP"], fill_value=0)
country_tbl = country_tbl.join(ca_tab.rename(columns={"SCP": "CA_SCP", "MCP": "CA_MCP"}), how="left").fillna(0)
country_tbl["CA_docs"] = country_tbl["CA_SCP"] + country_tbl["CA_MCP"]
country_tbl["MCP_ratio"] = np.where(country_tbl["CA_docs"] > 0, country_tbl["CA_MCP"] / country_tbl["CA_docs"], np.nan)
# Full-counting international share: of the country's papers, how many have a foreign co-author
intl = cl.assign(MCP=cl["n_countries"] > 1).groupby("Country")["MCP"].sum()
country_tbl["Intl_papers_full"] = intl
country_tbl["Intl_share_full_%"] = intl / country_tbl["TP_full"] * 100
country_tbl["First_year"] = cl.merge(df[["doc_id", "Year"]]).groupby("Country")["Year"].min()
country_tbl["Region"] = country_tbl.index.map(REGION)
country_tbl = country_tbl.sort_values(["TP_full", "TC"], ascending=False)
country_tbl.insert(0, "Rank", range(1, len(country_tbl) + 1))
int_cols = ["TP_full", "TC", "h_index", "CA_SCP", "CA_MCP", "CA_docs", "Intl_papers_full", "First_year"]
country_tbl[int_cols] = country_tbl[int_cols].astype(int)
country_tbl = country_tbl.round(2).reset_index()
country_tbl.to_csv(TAB / "T2_country_productivity.csv", index=False)
display(country_tbl.head(20))

# %%
# 4.2 Regions
reg = cl.assign(Region=cl["Country"].map(REGION))
region_tbl = reg.groupby("Region").agg(TP_full=("doc_id", "nunique"), TC=("Cited by", "sum"),
                                       Countries=("Country", "nunique"))
region_tbl["TP_frac"] = reg.groupby("Region")["frac"].sum()
region_tbl["Share_%"] = region_tbl["TP_full"] / len(df) * 100
region_tbl["CPP"] = region_tbl["TC"] / region_tbl["TP_full"]
region_tbl = region_tbl.sort_values("TP_full", ascending=False).round(2).reset_index()
region_tbl.to_csv(TAB / "T3_region_productivity.csv", index=False)
display(region_tbl)

# %%
# 4.3 Institution productivity and impact (full counting; harmonised names)
il = df[["doc_id", "Institutions", "Cited by", "Year"]].explode("Institutions").rename(columns={"Institutions": "Institution"})
inst_country = aff_long.groupby("Institution")["Country"].agg(lambda s: s.mode().iloc[0])
inst_tbl = il.groupby("Institution").agg(TP=("doc_id", "nunique"), TC=("Cited by", "sum"),
                                         h_index=("Cited by", h_index), First_year=("Year", "min"),
                                         Last_year=("Year", "max"))
inst_tbl["CPP"] = inst_tbl["TC"] / inst_tbl["TP"]
inst_tbl["Country"] = inst_country
doc_mcp = df.set_index("doc_id")["n_countries"] > 1
inst_tbl["Intl_papers"] = il.assign(MCP=il["doc_id"].map(doc_mcp)).groupby("Institution")["MCP"].sum().astype(int)
inst_tbl = inst_tbl.sort_values(["TP", "TC"], ascending=False).round(2)
inst_tbl.insert(0, "Rank", range(1, len(inst_tbl) + 1))
inst_tbl = inst_tbl.reset_index()
inst_tbl.to_csv(TAB / "T4_institution_productivity.csv", index=False)
print("Institutions with >= 2 documents:", (inst_tbl["TP"] >= 2).sum(), "| with >= 3:", (inst_tbl["TP"] >= 3).sum())
display(inst_tbl.head(25))

# %%
# Figure 2: top 15 countries, productivity (SCP/MCP by corresponding author) and citations (two panels, one axis each)
top_c = country_tbl.head(15).iloc[::-1]
fig, axes = plt.subplots(1, 2, figsize=(13, 6.8), sharey=True, gridspec_kw={"width_ratios": [1.3, 1]})
ax = axes[0]
ax.barh(top_c["Country"], top_c["CA_SCP"], color=BLUE, height=0.7, label="SCP (single-country)")
ax.barh(top_c["Country"], top_c["CA_MCP"], left=top_c["CA_SCP"], color=CAT[1], height=0.7,
        label="MCP (multiple-country)", edgecolor="white", linewidth=2)
for i, (_, r) in enumerate(top_c.iterrows()):
    ax.text(r["CA_docs"] + 0.3, i, f"{int(r['CA_docs'])}  (full count {int(r['TP_full'])})",
            va="center", fontsize=10.5, color=TEXT2)
ax.set_xlabel("Documents by corresponding-author country")
ax.set_title("A. Productivity and collaboration type", loc="left")
ax.legend(frameon=False, loc="lower right")
ax.set_xlim(0, top_c["CA_docs"].max() * 1.55)
ax = axes[1]
ax.barh(top_c["Country"], top_c["TC"], color=BLUE_DARK, height=0.7)
for i, (_, r) in enumerate(top_c.iterrows()):
    ax.text(r["TC"] + 8, i, f"{int(r['TC'])}  (CPP {r['CPP']:.1f})", va="center", fontsize=10.5, color=TEXT2)
ax.set_xlabel("Total citations (full counting)")
ax.set_title("B. Citation impact", loc="left")
ax.set_xlim(0, top_c["TC"].max() * 1.45)
fig.suptitle("Most productive countries (top 15)", x=0.01, ha="left", fontsize=18)
fig.text(0.01, -0.02, "Note. SCP/MCP follow the corresponding author's country; full count = documents with at "
         "least one author from the country. CPP = citations per paper.", fontsize=10, color=TEXT2)
fig.tight_layout()
savefig(fig, "F2_top_countries_scp_mcp_citations")

# %%
# Figure 3: top institutions (TP >= 3)
top_i = inst_tbl[inst_tbl["TP"] >= 3].iloc[::-1]
fig, ax = plt.subplots(figsize=(10, 0.42 * len(top_i) + 1.6))
ax.barh([f"{n} ({c})" for n, c in zip(top_i["Institution"], top_i["Country"])], top_i["TP"], color=BLUE, height=0.7)
for i, (_, r) in enumerate(top_i.iterrows()):
    ax.text(r["TP"] + 0.08, i, f"TC {int(r['TC'])}", va="center", fontsize=10.5, color=TEXT2)
ax.set_xlabel("Number of documents")
ax.set_xlim(0, top_i["TP"].max() + 1.5)
ax.set_title("Most productive institutions (three or more documents)", loc="left")
ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
savefig(fig, "F3_top_institutions")

# %%
# Figure 4: country production over the four shared periods (top 10 countries)
top10 = country_tbl.head(10)["Country"].tolist()
cp = (cl.merge(df[["doc_id", "Period"]]).query("Country in @top10")
        .groupby(["Country", "Period"])["doc_id"].nunique().unstack(fill_value=0)
        .reindex(index=top10, columns=PERIOD_ORDER, fill_value=0))
cp.to_csv(TAB / "T5_top10_countries_by_period.csv")
display(cp)
fig, ax = plt.subplots(figsize=(8.5, 6))
im = ax.imshow(cp.values, cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
    "b", ["#f2f7fe", "#9dc8f7", "#257de0", "#0e3d7e"]), aspect="auto")
ax.set_xticks(range(len(PERIOD_ORDER))); ax.set_xticklabels(PERIOD_ORDER)
ax.set_yticks(range(len(top10))); ax.set_yticklabels(top10)
for i in range(cp.shape[0]):
    for j in range(cp.shape[1]):
        v = cp.values[i, j]
        ax.text(j, i, str(v), ha="center", va="center", fontsize=12,
                color="white" if v > cp.values.max() * 0.5 else "#191919")
for s in ax.spines.values(): s.set_visible(False)
ax.set_title("Documents of the 10 most productive countries by period", loc="left")
ax.tick_params(length=0)
savefig(fig, "F4_top_countries_by_period")

# %% [markdown]
# ## 5. RQ2 – Scientific collaboration

# %%
# 5.1 Collaboration type per document
def collab_type(r):
    if r["n_authors"] <= 1:
        return "Single-authored"
    if r["n_countries"] > 1:
        return "International (multi-country)"
    if r["n_institutions"] > 1:
        return "Domestic inter-institutional"
    return "Intra-institutional"
TYPE_ORDER = ["Single-authored", "Intra-institutional", "Domestic inter-institutional", "International (multi-country)"]
df["Collab_type"] = df.apply(collab_type, axis=1)

ct = pd.crosstab(df["Period"], df["Collab_type"]).reindex(index=PERIOD_ORDER, columns=TYPE_ORDER, fill_value=0)
ct.loc["Total"] = ct.sum()
ct_pct = (ct.div(ct.sum(axis=1), axis=0) * 100).round(1)
auth_period = df.groupby("Period")["n_authors"].mean().reindex(PERIOD_ORDER)
collab_period = ct.copy()
collab_period.columns = [f"{c} (n)" for c in collab_period.columns]
for c in TYPE_ORDER:
    collab_period[f"{c} (%)"] = ct_pct[c]
collab_period["Mean authors per document"] = list(auth_period.round(2)) + [round(df["n_authors"].mean(), 2)]
collab_period.to_csv(TAB / "T6_collaboration_type_by_period.csv")
display(collab_period)

fig, ax = plt.subplots(figsize=(10, 4.6))
left = np.zeros(len(PERIOD_ORDER) + 1)
labels = PERIOD_ORDER + ["All"]
vals = ct_pct.copy(); vals.index = labels
for k, c in enumerate(TYPE_ORDER):
    ax.barh(labels[::-1], vals[c].values[::-1], left=left[::-1], color=CAT[k], height=0.65,
            edgecolor="white", linewidth=2, label=c)
    for i, (l, v) in enumerate(zip(left[::-1], vals[c].values[::-1])):
        if v >= 7:
            ax.text(l + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=11,
                    color="white" if k in (0, 5, 6) else "#191919")
    left = left + vals[c].values
ax.set_xlim(0, 100); ax.set_xlabel("Share of documents (%)")
ns = list(ct.sum(axis=1))
ax.set_yticks(range(len(labels))); ax.set_yticklabels([f"{l} (n = {n})" for l, n in zip(labels, ns)][::-1])
ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.18))
ax.set_title("Collaboration type by period", loc="left")
savefig(fig, "F5_collaboration_type_by_period")

# %%
# 5.2 Country co-authorship network (VOSviewer convention: full counting of links;
#     link strength = number of co-authored documents; total link strength = sum of a node's link strengths)
pairs_c = Counter()
for cs in df["Countries"]:
    for a, b in combinations(sorted(cs), 2):
        pairs_c[(a, b)] += 1
G_c = nx.Graph()
for _, r in country_tbl.iterrows():
    G_c.add_node(r["Country"], documents=int(r["TP_full"]), citations=int(r["TC"]), region=r["Region"])
for (a, b), w in pairs_c.items():
    G_c.add_edge(a, b, weight=w)
G_cn = G_c.subgraph([n for n in G_c if G_c.degree(n) > 0]).copy()   # countries with >= 1 link

comms_c = sorted(nx.community.louvain_communities(G_cn, weight="weight", resolution=1.0, seed=42),
                 key=lambda s: (-len(s), sorted(s)[0]))
cluster_c = {n: i + 1 for i, s in enumerate(comms_c) for n in s}
btw = nx.betweenness_centrality(G_cn, weight=None, normalized=True)
country_net = pd.DataFrame({
    "Country": list(G_c.nodes),
    "Documents": [G_c.nodes[n]["documents"] for n in G_c],
    "Links (partners)": [G_c.degree(n) for n in G_c],
    "Total link strength": [G_c.degree(n, weight="weight") for n in G_c],
    "Betweenness (normalised)": [round(btw.get(n, 0), 3) for n in G_c],
    "Cluster": [cluster_c.get(n, np.nan) for n in G_c],
    "Partners (co-authored docs)": [", ".join(f"{p} ({G_c[n][p]['weight']})" for p in
                                    sorted(G_c[n], key=lambda p: -G_c[n][p]["weight"])) for n in G_c],
}).sort_values(["Total link strength", "Documents"], ascending=False)
country_net.to_csv(TAB / "T7_country_network_metrics.csv", index=False)
country_links = (pd.DataFrame([(a, b, w) for (a, b), w in pairs_c.items()], columns=["Country A", "Country B", "Co-authored documents"])
                 .sort_values("Co-authored documents", ascending=False))
country_links.to_csv(TAB / "T8_country_collaboration_links.csv", index=False)
print(f"Country network: {G_c.number_of_nodes()} countries, {G_cn.number_of_nodes()} with >= 1 international link, "
      f"{G_cn.number_of_edges()} links, total link strength {sum(pairs_c.values())}, "
      f"density {nx.density(G_cn):.3f}, components {nx.number_connected_components(G_cn)}, "
      f"Louvain clusters {len(comms_c)}")
display(country_net.head(20))
display(country_links.head(20))

# %%
def packed_layout(G, seed=7, gap=0.35):
    """Lay out each connected component separately (Kamada-Kawai) and pack them in shelves,
    largest first, so that small dyads do not drift to the figure margins."""
    comps = sorted(nx.connected_components(G), key=lambda c: (-len(c), sorted(c)[0]))
    boxes = []
    for c in comps:
        H = G.subgraph(c)
        if len(c) == 1:
            p = {next(iter(c)): np.array([0.0, 0.0])}
        elif len(c) == 2:
            a, b = sorted(c); p = {a: np.array([-0.5, 0.0]), b: np.array([0.5, 0.0])}
        else:
            p = nx.kamada_kawai_layout(H, weight=None)
            p = {k: np.asarray(v) for k, v in p.items()}
        arr = np.array(list(p.values())); arr = arr - arr.min(axis=0)
        span = arr.max(axis=0); span[span == 0] = 1
        scale = 0.9 * np.sqrt(len(c))
        arr = arr / span.max() * scale
        boxes.append((dict(zip(p.keys(), arr)), arr.max(axis=0)))
    width = max(boxes[0][1][0] * 1.9, 6)
    pos, x, y, row_h = {}, 0.0, 0.0, 0.0
    for p, (w, h) in boxes:
        if x > 0 and x + w > width:
            x, y, row_h = 0.0, y - row_h - gap * 2.2, 0.0
        for k, v in p.items():
            pos[k] = np.array([x + v[0], y - (h - v[1])])
        x += w + gap * 2.2; row_h = max(row_h, h)
    return pos

def draw_network(G, clusters, size_attr, title, fname, note, size_scale=60, figsize=(13, 10), label_size=11,
                 label_min=0):
    from adjustText import adjust_text
    pos = packed_layout(G)
    fig, ax = plt.subplots(figsize=figsize)
    maxw = max([d["weight"] for *_, d in G.edges(data=True)] or [1])
    for u, v, d in G.edges(data=True):
        same = clusters.get(u) == clusters.get(v)
        col = CAT[clusters[u] - 1] if same and clusters.get(u, 99) <= len(CAT) else OTHER
        ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], color=col, alpha=0.5,
                lw=1.0 + 4.0 * (d["weight"] - 1) / max(maxw - 1, 1), zorder=1, solid_capstyle="round")
    texts = []
    for n in G:
        c = clusters.get(n, 99)
        col = CAT[c - 1] if c <= len(CAT) else OTHER
        ax.scatter(*pos[n], s=60 + size_scale * G.nodes[n][size_attr], color=col, edgecolor="white",
                   linewidth=1.5, zorder=3)
        if G.nodes[n][size_attr] >= label_min:
            texts.append(ax.text(pos[n][0], pos[n][1], n, fontsize=label_size, color="#191919", zorder=4))
    ax.axis("off"); ax.margins(0.06)
    adjust_text(texts, ax=ax, expand=(1.15, 1.4), arrowprops=dict(arrowstyle="-", color="#b3b3b3", lw=0.6))
    n_cl = max(clusters.values())
    handles = [Line2D([0], [0], marker="o", lw=0, markersize=10, markerfacecolor=CAT[i],
                      markeredgecolor="white", label=f"Cluster {i + 1}") for i in range(min(n_cl, len(CAT)))]
    if n_cl > len(CAT):
        handles.append(Line2D([0], [0], marker="o", lw=0, markersize=10, markerfacecolor=OTHER,
                              markeredgecolor="white", label=f"Clusters {len(CAT) + 1}–{n_cl}"))
    ax.legend(handles=handles, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.set_title(title, loc="left")
    fig.text(0.01, 0.01, note, fontsize=10, color=TEXT2)
    savefig(fig, fname)
    return pos

pos_c = draw_network(G_cn, cluster_c, "documents",
                     "Country co-authorship network (countries with at least one international link)",
                     "F6_country_coauthorship_network",
                     "Note. Node size = documents (full counting); line width = co-authored documents; colour = Louvain cluster. "
                     "Countries without international co-authorship are omitted.", size_scale=28, figsize=(13, 9.5))

# %%
# 5.3 Collaboration among the major contributors (top 10 countries): partner matrix
M = pd.DataFrame(0, index=top10, columns=top10)
for (a, b), w in pairs_c.items():
    if a in top10 and b in top10:
        M.loc[a, b] = M.loc[b, a] = w
for c in top10:
    M.loc[c, c] = int(country_tbl.set_index("Country").loc[c, "TP_full"])
M.to_csv(TAB / "T9_top10_country_collaboration_matrix.csv")
display(M)

major = country_tbl.head(10).set_index("Country")
major_collab = pd.DataFrame({
    "Documents (full)": major["TP_full"],
    "International papers": major["Intl_papers_full"],
    "International share (%)": major["Intl_share_full_%"],
    "MCP ratio (corresponding author)": major["MCP_ratio"],
    "Partner countries": [G_c.degree(c) for c in major.index],
    "Total link strength": [G_c.degree(c, weight="weight") for c in major.index],
    "Main partners": [", ".join(f"{p} ({G_c[c][p]['weight']})" for p in sorted(G_c[c], key=lambda p: -G_c[c][p]['weight'])[:5]) or "—"
                      for c in major.index],
}).round(2)
major_collab.to_csv(TAB / "T10_major_contributors_collaboration.csv")
display(major_collab)

# %%
# 5.4 Institution co-authorship network (institutions linked through co-authored documents)
pairs_i = Counter()
for ins in df["Institutions"]:
    for a, b in combinations(sorted(ins), 2):
        pairs_i[(a, b)] += 1
G_i = nx.Graph()
inst_idx = inst_tbl.set_index("Institution")
for n, r in inst_idx.iterrows():
    G_i.add_node(n, documents=int(r["TP"]), country=r["Country"])
for (a, b), w in pairs_i.items():
    G_i.add_edge(a, b, weight=w)
G_in = G_i.subgraph([n for n in G_i if G_i.degree(n) > 0]).copy()
comps = sorted(nx.connected_components(G_in), key=len, reverse=True)
comms_i = sorted(nx.community.louvain_communities(G_in, weight="weight", seed=42), key=lambda s: (-len(s), sorted(s)[0]))
cluster_i = {n: i + 1 for i, s in enumerate(comms_i) for n in s}
inst_net = pd.DataFrame({
    "Institution": list(G_i.nodes),
    "Country": [G_i.nodes[n]["country"] for n in G_i],
    "Documents": [G_i.nodes[n]["documents"] for n in G_i],
    "Links (partner institutions)": [G_i.degree(n) for n in G_i],
    "Total link strength": [G_i.degree(n, weight="weight") for n in G_i],
    "Foreign partners": [sum(1 for p in G_i[n] if G_i.nodes[p]["country"] != G_i.nodes[n]["country"]) for n in G_i],
    "Cluster": [cluster_i.get(n, np.nan) for n in G_i],
}).sort_values(["Total link strength", "Documents"], ascending=False)
inst_net.to_csv(TAB / "T11_institution_network_metrics.csv", index=False)
inst_links = pd.DataFrame([(a, inst_idx.loc[a, "Country"], b, inst_idx.loc[b, "Country"], w)
                           for (a, b), w in pairs_i.items()],
                          columns=["Institution A", "Country A", "Institution B", "Country B", "Co-authored documents"])
inst_links["Cross-border"] = inst_links["Country A"] != inst_links["Country B"]
inst_links = inst_links.sort_values("Co-authored documents", ascending=False)
inst_links.to_csv(TAB / "T12_institution_collaboration_links.csv", index=False)
print(f"Institution network: {G_i.number_of_nodes()} institutions, {G_in.number_of_nodes()} with >= 1 link, "
      f"{G_in.number_of_edges()} links ({inst_links['Cross-border'].sum()} cross-border), "
      f"components {len(comps)}, largest component {len(comps[0])} institutions, density {nx.density(G_in):.3f}")
display(inst_net.head(20))
display(inst_links.head(20))

# %%
# Figure 7: institution network restricted to components that contain at least one institution with >= 2 documents
keep = set().union(*[c for c in comps if max(G_i.nodes[n]["documents"] for n in c) >= 2])
G_ik = G_in.subgraph(keep).copy()
comms_k = sorted(nx.community.louvain_communities(G_ik, weight="weight", seed=42), key=lambda s: (-len(s), sorted(s)[0]))
cluster_k = {n: i + 1 for i, s in enumerate(comms_k) for n in s}
# relabel nodes with country code for readability
short = {n: (n if len(n) <= 38 else n[:36] + "…") for n in G_ik}
G_ik_lab = nx.relabel_nodes(G_ik, short)
cluster_k_lab = {short[n]: c for n, c in cluster_k.items()}
draw_network(G_ik_lab, cluster_k_lab, "documents",
             "Institution co-authorship network (groups containing an institution with two or more documents)",
             "F7_institution_coauthorship_network",
             "Note. Node size = documents; line width = co-authored documents; colour = Louvain cluster (clusters beyond 8 in grey).",
             size_scale=45, figsize=(17, 14), label_size=9)
print("Institutions drawn:", G_ik.number_of_nodes(), "| clusters:", len(comms_k))

# %%
# 5.5 Thailand-centred view (CPB cell 5.4.3), reported for the authors' national context
target = "Thailand"
th_docs = df[df["Countries"].apply(lambda c: target in c)]
print(f"{target}: {len(th_docs)} documents; collaboration types:", th_docs["Collab_type"].value_counts().to_dict())
print("Partner countries:", {p: G_c[target][p]["weight"] for p in G_c[target]} if target in G_c else {})
display(th_docs[["Year", "Title", "Source title", "Institutions", "Countries", "Cited by"]])
th_docs[["Year", "Authors", "Title", "Source title", "Institutions", "Countries", "Collab_type", "Cited by", "DOI"]] \
    .to_csv(TAB / "T13_thailand_documents.csv", index=False)

# %% [markdown]
# ## 6. Supplementary bibliometric indicators (sources, authors, most-cited documents)

# %%
src = df.groupby("Source title").agg(TP=("doc_id", "count"), TC=("Cited by", "sum"),
                                     h_index=("Cited by", h_index), First_year=("Year", "min"))
src["CPP"] = (src["TC"] / src["TP"]).round(2)
src = src.sort_values(["TP", "TC"], ascending=False).reset_index()
src.to_csv(TAB / "T14_top_sources.csv", index=False)
display(src.head(15))

auth = authors_long.groupby("Author").agg(TP=("doc_id", "nunique"), TC=("Cited by", "sum"))
auth = auth.sort_values(["TP", "TC"], ascending=False).reset_index()
auth["Author"] = auth["Author"].str.replace(r"\s*\(\d+\)$", "", regex=True)
auth.to_csv(TAB / "T15_top_authors.csv", index=False)
display(auth.head(15))

mc = df.sort_values("Cited by", ascending=False).head(20)[
    ["Authors", "Year", "Title", "Source title", "Countries", "Collab_type", "Cited by", "DOI"]].copy()
mc["Cites per year"] = (mc["Cited by"] / (2027 - df.loc[mc.index, "Year_coded"])).round(2)
mc["Countries"] = mc["Countries"].str.join("; ")
mc.to_csv(TAB / "T16_most_cited_documents.csv", index=False)
display(mc)

# %%
# 7. Exports for VOSviewer / Gephi and a combined workbook
def vos_files(G, clusters, stem, label_attr="documents"):
    ids = {n: i + 1 for i, n in enumerate(G.nodes)}
    pd.DataFrame({"id": [ids[n] for n in G], "label": list(G.nodes),
                  "cluster": [clusters.get(n, 0) for n in G],
                  "weight<Documents>": [G.nodes[n][label_attr] for n in G],
                  "weight<Total link strength>": [G.degree(n, weight="weight") for n in G]}) \
        .to_csv(NET / f"{stem}_vosviewer_map.txt", sep="\t", index=False)
    pd.DataFrame([(ids[u], ids[v], d["weight"]) for u, v, d in G.edges(data=True)]) \
        .to_csv(NET / f"{stem}_vosviewer_network.txt", sep="\t", index=False, header=False)
    H = G.copy()
    for n in H: H.nodes[n]["cluster"] = clusters.get(n, 0)
    nx.write_graphml(H, NET / f"{stem}.graphml")

vos_files(G_cn, cluster_c, "country_coauthorship")
vos_files(G_in, cluster_i, "institution_coauthorship")

with pd.ExcelWriter(OUT / "bibliometric_RQ1_RQ2_tables.xlsx") as xw:
    for name, t in [("T0 main info", main_info), ("T1 annual", annual), ("T2 countries", country_tbl),
                    ("T3 regions", region_tbl), ("T4 institutions", inst_tbl), ("T5 countries x period", cp.reset_index()),
                    ("T6 collab type x period", collab_period.reset_index()),
                    ("T7 country network", country_net), ("T8 country links", country_links),
                    ("T9 top10 matrix", M.reset_index().rename(columns={"index": "Country"})),
                    ("T10 major collab", major_collab.reset_index()),
                    ("T11 inst network", inst_net), ("T12 inst links", inst_links),
                    ("T13 Thailand", th_docs[["Year", "Title", "Source title", "Countries", "Collab_type", "Cited by"]]
                        .assign(Countries=lambda d: d["Countries"].str.join("; "))),
                    ("T14 sources", src), ("T15 authors", auth), ("T16 most cited", mc),
                    ("Affiliation parsing log", aff_long)]:
        t.to_excel(xw, sheet_name=name[:31], index=False)

doc_out = df[["doc_id", "EID", "Year", "Period", "Title", "Source title", "Cited by", "n_authors",
              "n_institutions", "n_countries", "CA_Country", "CA_source", "Collab_country", "Collab_type"]].copy()
doc_out["Countries"] = df["Countries"].str.join("; ")
doc_out["Institutions"] = df["Institutions"].str.join("; ")
doc_out.to_csv(TAB / "document_level_bibliometric_codes.csv", index=False)
print("Outputs written to", OUT)
