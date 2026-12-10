"""Stage 1: preprocessing (adapted from CPB notebook sections 3 and 6)."""
import re, json, pickle
import numpy as np, pandas as pd, spacy
from gensim.models.phrases import Phrases, ENGLISH_CONNECTOR_WORDS
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

OUT = "/tmp/claude-0/-home-user/8c152059-0a7a-521e-afa4-4493552b6d4d/scratchpad/lda/out_"
WORK = "/tmp/claude-0/-home-user/8c152059-0a7a-521e-afa4-4493552b6d4d/scratchpad/lda/"
df = pd.read_csv("/mnt/project-files/screening/scopus-res-dev_included.csv", low_memory=False)
df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
n0 = len(df)

# 3.1 copyright removal (CPB regex) + publisher boilerplate variants
def strip_copy(x):
    x = re.sub(r"\s*(?:Copyright\s*)?©.*\Z", "", str(x), flags=re.I | re.S)
    x = re.sub(r"\s*(?:Copyright|\(c\))\s+\d{4}.*\Z", "", x, flags=re.I | re.S)
    x = re.sub(r"\s*All rights reserved\.?.*\Z", "", x, flags=re.I | re.S)
    return x.strip()
df["Abstract_clean"] = df["Abstract"].fillna("").apply(strip_copy)
n_copy = (df["Abstract_clean"].str.len() != df["Abstract"].fillna("").str.len()).sum()
df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype(int)
df["Year_coded"] = df["Year"].clip(upper=2026)  # single 2027 in-press record coded 2026
df["Period"] = pd.cut(df["Year_coded"], [2006, 2011, 2016, 2021, 2026],
                      labels=["2007-2011", "2012-2016", "2017-2021", "2022-2026"]).astype(str)
df["doc_id"] = np.arange(1, len(df) + 1)

# structured-abstract headings
HEAD = r"\b(purpose|design/methodology/approach|methodology/approach|originality/value|research limitations/implications|practical implications|social implications|findings|background|objectives?|methods?|results?|conclusions?)\s*:"
df["Abstract_clean"] = df["Abstract_clean"].str.replace(HEAD, " ", flags=re.I, regex=True)

# 6.2 weighted text (CPB: keywords x2, title x2, abstract x1)
kw = df["Author Keywords"].fillna("").str.replace(";", ".", regex=False)
df["text"] = ((kw + ". ") * 2 + (df["Title"].fillna("") + ". ") * 2 + df["Abstract_clean"])
df["text"] = (df["text"].str.lower()
              .str.replace(r"https?://\S+|www\.\S+", " ", regex=True)
              .str.replace(r"\S+@\S+", " ", regex=True))

# Protect construct phrases before lemmatising so domain stop-words cannot break them
PROTECT = [
    (r"research[- ]skills?", "research_skill"),
    (r"research competenc(?:ies|es|e|y)", "research_competence"),
    (r"research capacit(?:ies|y)", "research_capacity"),
    (r"research literac(?:ies|y)", "research_literacy"),
    (r"research self[- ]efficacy", "research_self_efficacy"),
    (r"action[- ]research", "action_research"),
    (r"professional development", "professional_development"),
    (r"professional learning", "professional_learning"),
    (r"higher education", "higher_education"),
    (r"teacher education", "teacher_education"),
    (r"teacher educators?", "teacher_educator"),
    (r"self[- ]efficacy", "self_efficacy"),
    (r"early[- ]career", "early_career"),
    (r"evidence[- ]based", "evidence_based"),
    (r"capacity[- ]building", "capacity_building"),
]
for pat, rep in PROTECT:
    df["text"] = df["text"].str.replace(pat, rep, regex=True)

nlp = spacy.load("en_core_web_sm", disable=["ner", "parser"])
def lemmatise(t):
    out = []
    for tok in nlp(t):
        if "_" in tok.text:
            w = re.sub(r"[^a-z_]", "", tok.text.lower()).strip("_")
            if w: out.append(w)
        elif tok.is_alpha:
            out.append(tok.lemma_.lower())
    return out
docs = [lemmatise(t) for t in df["text"]]
# unweighted version (each field once) is used only to learn collocations, so repetition does not inflate counts
once = ((kw + ". ") + (df["Title"].fillna("") + ". ") + df["Abstract_clean"]).str.lower()
for pat, rep in PROTECT:
    once = once.str.replace(pat, rep, regex=True)
docs_once = [lemmatise(t) for t in once]

# 6.3 stop-words: sklearn English + CPB extra_stop (comma bug fixed) + academic boilerplate
cpb_extra = {"study", "studies", "research", "result", "results", "finding", "findings", "method", "methods",
             "analysis", "data", "paper", "article", "using", "used", "based", "aim", "aims", "purpose",
             "significant", "participants", "researcher", "teacher", "teachers", "development",
             "developing", "education", "educator"}
boiler = {"use", "also", "however", "include", "including", "show", "find", "examine", "explore", "investigate",
          "present", "provide", "suggest", "indicate", "reveal", "identify", "conduct", "approach", "result",
          "finding", "implication", "conclusion", "objective", "methodology", "design", "originality", "value",
          "elsevier", "springer", "taylor", "francis", "wiley", "sage", "emerald", "ltd", "publish", "publishing",
          "author", "license", "licensee", "access", "open", "creative", "commons", "rights", "reserve", "inc",
          "et", "al", "base", "ii", "iii", "aim", "purpose", "participant", "researcher", "develop", "educator", "datum"}
# confirmed by the author 2026-12-09 (groups B, C, D and optional group E of stopword_suggestions.csv)
boiler |= {"copyright", "right", "reserved", "authors", "published", "licence", "exclusive", "informa", "uk",
           "limited", "objective", "conclusion", "sample", "apply", "collect", "report", "contribute", "offer",
           "draw", "involve", "make", "new", "different", "key", "year", "time", "employ", "discuss", "highlight",
           "data", "teachers", "developing", "enhance", "improve", "increase", "promote", "foster", "strengthen"}
STOP = set(ENGLISH_STOP_WORDS) | cpb_extra | boiler
docs = [[w for w in d if (w not in STOP and len(w) >= 3)] for d in docs]
docs_once = [[w for w in d if (w not in STOP and len(w) >= 3)] for d in docs_once]

# Collocations: NPMI >= 0.5, min count 5
phr = Phrases(docs_once, min_count=5, threshold=0.5, scoring="npmi", connector_words=ENGLISH_CONNECTOR_WORDS)
docs = [phr[d] for d in docs]
learned = sorted({w for d in docs for w in d if "_" in w})

# 6.4 DTM: min_df 3 docs, max_df 0.80
vec = CountVectorizer(analyzer=lambda x: x, min_df=3, max_df=0.80)
X = vec.fit_transform(docs)
vocab = vec.get_feature_names_out()
removed_hi = sorted(vec.stop_words_ if hasattr(vec, "stop_words_") else [])
dfreq = np.asarray((X > 0).sum(0)).ravel()
docs_f = [[w for w in d if w in set(vocab)] for d in docs]
lens = np.array([len(d) for d in docs_f])

pickle.dump(dict(docs_once=[phr[d] for d in docs_once], df=df, docs=docs_f, X=X, vocab=vocab, vec_vocab=vec.vocabulary_), open(WORK + "prep.pkl", "wb"))
pd.DataFrame({"term": vocab, "doc_freq": dfreq, "total_freq": np.asarray(X.sum(0)).ravel()}).sort_values(
    "total_freq", ascending=False).to_csv(OUT + "lda_vocabulary.csv", index=False)
with open(OUT + "lda_stopwords.txt", "w") as f:
    f.write("# scikit-learn ENGLISH_STOP_WORDS (318 words) plus:\n# CPB extra_stop\n" + "\n".join(sorted(cpb_extra))
            + "\n# academic / publisher boilerplate\n" + "\n".join(sorted(boiler - cpb_extra)) + "\n")
hi = pd.Series(dfreq, index=vocab).sort_values(ascending=False)
summary = dict(records=n0, copyright_removed=int(n_copy), vocab=int(len(vocab)), tokens=int(lens.sum()),
               median_tokens=float(np.median(lens)), min_tokens=int(lens.min()),
               learned_phrases=learned, top_docfreq=hi.head(30).to_dict(),
               periods=df["Period"].value_counts().sort_index().to_dict())
json.dump(summary, open(WORK + "prep_summary.json", "w"), indent=1, default=int)
print(json.dumps(summary, indent=1, default=int))
