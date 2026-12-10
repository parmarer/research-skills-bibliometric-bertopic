# Shared settings for the BERTopic workstream
import numpy as np, pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS
from umap import UMAP
from hdbscan import HDBSCAN
from bertopic import BERTopic
from bertopic.vectorizers import ClassTfidfTransformer
import re as _re2
def _keep_underscores(self, documents):
    docs = [str(d).replace("\n", " ").replace("\t", " ") for d in documents]
    docs = [_re2.sub(r"[^A-Za-z0-9_ ]+", "", d) for d in docs]
    return [d if d else "emptydoc" for d in docs]
BERTopic._preprocess_text = _keep_underscores   # protected phrases such as research_skill survive c-TF-IDF

OUT = "/mnt/project-files/topic-modeling/bertopic"

# ---- Stop words: the list confirmed by the author on 9 December 2026 (LDA thread,
# topic-modeling/lda/stopword_suggestions.csv). Groups B, C and D are removed; group E
# ("Review", optional intervention verbs) is kept; groups F and G are protected.
# The LDA list is lemma-based; BERTopic's vectorizer is not lemmatised, so inflected forms are added.
import pandas as _pd, re as _re
SW_FILE = "/mnt/project-files/topic-modeling/lda/stopword_suggestions.csv"
try:
    _sw = _pd.read_csv(SW_FILE)
    _REMOVE = set(_sw.loc[_sw.recommendation.isin(["Remove", "Remove as single words"]), "word"].str.lower())
except FileNotFoundError:   # fallback copy of the confirmed groups B-D
    _REMOVE = set("""copyright reserve right author publish publishing license licence licensee exclusive taylor francis
    informa uk limited ltd inc elsevier springer wiley sage emerald study paper article aim purpose objective result finding
    conclusion implication method methodology approach design analysis data datum participant sample significant base use
    conduct examine explore investigate identify reveal indicate suggest show provide present discuss highlight include employ
    apply collect report contribute offer draw involve make new different key also however year time research teacher teachers
    education development develop developing researcher educator""".split())
def _inflect(w):
    f = {w, w + "s", w + "es", w + "ed", w + "d", w + "ing"}
    if w.endswith("y"): f |= {w[:-1] + "ies", w[:-1] + "ied"}
    if w.endswith("e"): f |= {w[:-1] + "ing"}
    if w.endswith("is"): f |= {w[:-2] + "es"}       # analysis -> analyses
    return f
_IRREG = {"studies", "findings", "results", "data", "made", "drawn", "drew", "shown", "showed", "rights", "reserved",
          "authors", "years", "times", "researchers", "educators", "analyses", "based", "methods", "samples", "used", "using"}
STOP_REMOVE = set().union(*[_inflect(w) for w in _REMOVE]) | _IRREG | {"keywords"}   # "Keywords:" label added to each document
PROTECTED_PHRASES = [  # group F, joined before stop-word removal
    (r"action research", "action_research"),          # first, so "action research skills" -> action_research skills
    (r"research self efficacy", "research_self_efficacy"),
    (r"research skills?", "research_skill"),
    (r"research competen(?:ce|ces|cy|cies)", "research_competence"),
    (r"research capacit(?:y|ies)", "research_capacity"),
    (r"research literac(?:y|ies)", "research_literacy"),
    (r"professional development", "professional_development"),
    (r"teacher education", "teacher_education"),
    (r"teacher educators?", "teacher_educator"),
    (r"higher education", "higher_education"),
    (r"capacity building", "capacity_building"),
]
PROTECTED_WORDS = {"skill", "skills", "professional", "teaching", "practice", "practices", "university", "universities",
                   "academic", "academics", "faculty", "staff", "lecturer", "lecturers", "school", "schools", "student",
                   "students", "capacity", "competence", "literacy", "training", "program", "programs", "programme",
                   "support", "need", "needs", "model", "models", "survey", "interview", "interviews", "qualitative",
                   "review", "case", "publication", "publications"}
STOP_WORDS = sorted((set(ENGLISH_STOP_WORDS) | STOP_REMOVE) - PROTECTED_WORDS)

import re as _re
def repr_text(s):
    """Representation text: hyphens and slashes become spaces (BERTopic strips punctuation before c-TF-IDF,
    which would otherwise fuse 'capacity-building' into 'capacitybuilding')."""
    s = _re.sub(r"\s+", " ", _re.sub(r"[-\u2010-\u2015/]", " ", str(s))).strip()
    for pat, rep in PROTECTED_PHRASES:
        s = _re.sub(r"\b" + pat + r"\b", rep, s, flags=_re.I)
    return s

def _base_vectorizer(**kw):
    return CountVectorizer(stop_words=STOP_WORDS, lowercase=True, ngram_range=(1, 2),
                           token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z_]{2,}\b", **kw)

VOCAB = None
def set_vocabulary(docs_repr, min_df=2, max_df=0.9):
    """Document-level vocabulary: a term must occur in at least `min_df` documents (removes single-study
    acronyms and names) and in no more than `max_df` of documents."""
    global VOCAB
    v = _base_vectorizer(min_df=min_df, max_df=max_df).fit(docs_repr)
    VOCAB = sorted(v.vocabulary_)
    return VOCAB

def make_vectorizer(min_df=1, max_df=1.0):
    # Inside BERTopic the vectorizer is fitted on one concatenated document per topic, so the
    # document-level limits are imposed through the fixed vocabulary instead.
    if VOCAB is not None:
        return _base_vectorizer(vocabulary=VOCAB)
    return _base_vectorizer(min_df=min_df, max_df=max_df)

def make_model(n_neighbors=10, min_cluster_size=6, min_samples=3, seed=42, n_components=5,
               representation_model=None, selection="eom"):
    umap_model = UMAP(n_neighbors=n_neighbors, n_components=n_components, min_dist=0.0, metric="cosine",
                      random_state=seed, low_memory=False)
    hdb = HDBSCAN(min_cluster_size=min_cluster_size, min_samples=min_samples, metric="euclidean",
                  cluster_selection_method=selection, prediction_data=True)
    return BERTopic(embedding_model=None, umap_model=umap_model, hdbscan_model=hdb,
                    vectorizer_model=make_vectorizer(),
                    ctfidf_model=ClassTfidfTransformer(reduce_frequent_words=True, bm25_weighting=True),
                    representation_model=representation_model, calculate_probabilities=False,
                    nr_topics=None, top_n_words=10, verbose=False)

# ---- evaluation helpers --------------------------------------------------
_analyzer = None
def tokenised(docs):
    global _analyzer
    vec = make_vectorizer(min_df=2, max_df=0.9).fit(docs)
    an = vec.build_analyzer(); vocab = set(vec.vocabulary_)
    return [[t for t in an(d) if t in vocab] for d in docs]

def coherence(topic_words, texts, measure="c_npmi"):
    from gensim.corpora import Dictionary
    from gensim.models.coherencemodel import CoherenceModel
    d = Dictionary(texts)
    tw = [[w for w in ws if w in d.token2id] for ws in topic_words]
    tw = [w for w in tw if len(w) >= 2]
    if not tw: return np.nan
    return CoherenceModel(topics=tw, texts=texts, dictionary=d, coherence=measure, topn=10, processes=1).get_coherence()

def diversity(model, topn=25):
    words = []
    for t in model.get_topics():
        if t == -1: continue
        words += [w for w, _ in model.get_topic(t)[:topn]]
    return len(set(words)) / max(len(words), 1)

def topic_words(model, topn=10):
    return [[w for w, _ in model.get_topic(t)[:topn]] for t in sorted(model.get_topics()) if t != -1]
