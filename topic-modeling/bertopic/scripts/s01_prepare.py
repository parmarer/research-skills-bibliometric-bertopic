# Step 1. Corpus preparation and record attributes (adapted from the CPB EDA notebook, sections 3.1-3.4 and 5.4)
import re, numpy as np, pandas as pd
from pathlib import Path

SRC = Path("/mnt/project-files/screening/scopus-res-dev_included.csv")
OUT = Path("/mnt/project-files/topic-modeling/bertopic")
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SRC, low_memory=False)
df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
n0 = len(df)

# 3.1 Copyright / publisher statements (CPB rule, extended)
log = []
def clean_abstract(s):
    s0 = str(s)
    s = re.sub(r"\s*(?:Copyright\s*)?©.*\Z", "", s0, flags=re.I | re.S)
    s = re.sub(r"\s*Copyright\s+(?:\(c\)\s*)?\d{4}.*\Z", "", s, flags=re.I | re.S)
    s = re.sub(r"\s*(?:Published by|All rights reserved|This (?:article|content) is licensed).*\Z", "", s, flags=re.I | re.S)
    # structured-abstract headings
    s = re.sub(r"\b(?:Purpose|Design/methodology/approach|Findings|Originality/value|Research limitations/implications|"
               r"Practical implications|Social implications|Background|Objectives?|Methods?|Results|Conclusions?)\s*:\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s
df["Abstract_clean"] = df["Abstract"].apply(clean_abstract)
df["chars_removed"] = df["Abstract"].str.len() - df["Abstract_clean"].str.len()

# 3.2 English only, 3.3 types
df = df[df["Language of Original Document"].fillna("").str.strip().str.casefold().eq("english")].copy()
df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype(int)
df["Cited by"] = pd.to_numeric(df["Cited by"], errors="coerce").fillna(0).astype(int)

# 3.4 Duplicates (EID, then DOI, then title+year), as in CPB notebook
eid = df["EID"].fillna("").astype(str).str.strip()
doi = df["DOI"].fillna("").astype(str).str.strip().str.lower()
key = eid.mask(eid.eq(""), doi)
key = key.mask(key.eq(""), df["Title"].str.lower().str.strip() + "_" + df["Year"].astype(str))
title_key = df["Title"].str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
dups = key.duplicated() | title_key.duplicated()
df = df.loc[~dups].reset_index(drop=True)
df["doc_id"] = np.arange(1, len(df) + 1)

# Year coding: in-press 2027 -> 2026; five-year periods
df["Year_model"] = df["Year"].clip(upper=2026)
bins = [(2007, 2011, "P1 2007-2011"), (2012, 2016, "P2 2012-2016"), (2017, 2021, "P3 2017-2021"), (2022, 2026, "P4 2022-2026")]
df["Period"] = df["Year_model"].apply(lambda y: next(l for a, b, l in bins if a <= y <= b))

# Embedding text: natural language, title + abstract + author keywords
kw = df["Author Keywords"].fillna("").str.replace(r"\s*;\s*", "; ", regex=True).str.strip()
df["text_embed"] = (df["Title"].str.strip().str.rstrip(".") + ". " + df["Abstract_clean"]
                    + np.where(kw.ne(""), " Keywords: " + kw + ".", ""))

# Countries (CPB rule: last comma segment of each affiliation)
FIX = {"Cape-Peninsula University of Technology": "South Africa"}
REGION = {
 "Australia":"Oceania","New Zealand":"Oceania",
 "Austria":"Europe","Belgium":"Europe","Denmark":"Europe","Finland":"Europe","France":"Europe","Germany":"Europe","Greece":"Europe",
 "Ireland":"Europe","Italy":"Europe","Latvia":"Europe","Netherlands":"Europe","Norway":"Europe","Poland":"Europe","Portugal":"Europe",
 "Russian Federation":"Europe","Spain":"Europe","Sweden":"Europe","Switzerland":"Europe","Ukraine":"Europe","United Kingdom":"Europe",
 "Canada":"North America","United States":"North America","Mexico":"Latin America",
 "Brazil":"Latin America","Chile":"Latin America","Ecuador":"Latin America","Peru":"Latin America","Venezuela":"Latin America",
 "Cambodia":"East and Southeast Asia","China":"East and Southeast Asia","Indonesia":"East and Southeast Asia","Japan":"East and Southeast Asia",
 "Malaysia":"East and Southeast Asia","Philippines":"East and Southeast Asia","Singapore":"East and Southeast Asia","South Korea":"East and Southeast Asia",
 "Taiwan":"East and Southeast Asia","Thailand":"East and Southeast Asia","Viet Nam":"East and Southeast Asia",
 "India":"South and Central Asia","Pakistan":"South and Central Asia","Kazakhstan":"South and Central Asia",
 "Egypt":"Middle East and North Africa","Iran":"Middle East and North Africa","Israel":"Middle East and North Africa","Jordan":"Middle East and North Africa",
 "Oman":"Middle East and North Africa","Qatar":"Middle East and North Africa","Saudi Arabia":"Middle East and North Africa",
 "Turkey":"Middle East and North Africa","United Arab Emirates":"Middle East and North Africa",
 "Nigeria":"Sub-Saharan Africa","South Africa":"Sub-Saharan Africa","Tanzania":"Sub-Saharan Africa","Zimbabwe":"Sub-Saharan Africa",
}
def countries(aff):
    out = []
    for p in str(aff).split(";"):
        c = p.strip().rsplit(",", 1)[-1].strip()
        c = FIX.get(c, c)
        if c: out.append(c)
    return out
df["countries_all"] = df["Affiliations"].apply(countries)
df["Country_first"] = df["countries_all"].str[0].fillna("Unknown")
df["Region_first"] = df["Country_first"].map(REGION).fillna("Unknown")
df["n_authors"] = df["Authors"].fillna("").apply(lambda x: len([a for a in x.split(";") if a.strip()]))
df["n_countries"] = df["countries_all"].apply(lambda x: len(set(x)))
df["Collaboration"] = np.select(
    [df["n_authors"] <= 1, df["n_countries"] > 1], ["Single author", "International"], default="Domestic")

# Setting (abstract-based keyword rule)
he = re.compile(r"universit|higher education|faculty|lecturer|academic staff|academics\b|college|professor|tertiary|scholar", re.I)
sc = re.compile(r"\bschool|K-12|primary|secondary|elementary|kindergarten|early childhood|in-service teacher|classroom teacher", re.I)
def setting(t):
    h, s = bool(he.search(t)), bool(sc.search(t))
    return "Higher education" if h and not s else "School" if s and not h else "Mixed or unclear"
df["Setting"] = (df["Title"] + " " + df["Abstract_clean"]).apply(setting)

keep = ["doc_id","EID","DOI","Authors","Title","Year","Year_model","Period","Source title","Cited by",
        "Author Keywords","Abstract_clean","text_embed","Country_first","Region_first","countries_all",
        "n_authors","n_countries","Collaboration","Setting"]
df["countries_all"] = df["countries_all"].apply(lambda x: "; ".join(dict.fromkeys(x)))
df[keep].to_csv(f"{OUT}/corpus_clean.csv", index=False)
pd.DataFrame({"doc_id": df["doc_id"], "Title": df["Title"], "chars_removed": df["chars_removed"]}).to_csv(f"{OUT}/preprocessing_log.csv", index=False)

print(f"Input records: {n0}; duplicates removed: {int(dups.sum())}; documents: {len(df)}")
print("Abstracts with boilerplate removed:", int((df['chars_removed'] > 0).sum()))
print(df["Period"].value_counts().sort_index().to_string())
print(df["Setting"].value_counts().to_string()); print(df["Collaboration"].value_counts().to_string())
print(df["Region_first"].value_counts().to_string())
print(df["Country_first"].value_counts().head(12).to_string())
print("Embedding text words: median", df["text_embed"].str.split().str.len().median())
