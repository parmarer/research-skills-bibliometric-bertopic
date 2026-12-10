import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BIB = '/mnt/project-files/bibliometric/figures/'
BT = '/mnt/project-files/topic-modeling/bertopic/figures/'
OUT = '/mnt/project-files/manuscript/'

doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(1)
sec.top_margin = sec.bottom_margin = Inches(1)

st = doc.styles['Normal']
st.font.name = 'Times New Roman'
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
st.font.size = Pt(12)
st.paragraph_format.line_spacing = 1.5
st.paragraph_format.space_after = Pt(6)
for lvl, size in [(1, 14), (2, 12), (3, 12)]:
    h = doc.styles[f'Heading {lvl}']
    h.font.name = 'Times New Roman'
    h.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.italic = (lvl == 3)
    h.font.color.rgb = RGBColor(0, 0, 0)
    h.paragraph_format.space_before = Pt(12)
    h.paragraph_format.space_after = Pt(6)

# page numbers
def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for t, txt in [('begin', None), (None, 'PAGE'), ('end', None)]:
        if t:
            e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), t); r._r.append(e)
        else:
            e = OxmlElement('w:instrText'); e.set(qn('xml:space'), 'preserve'); e.text = txt; r._r.append(e)
add_page_number(sec)

TOKEN = re.compile(r'(\*\*.+?\*\*|\*.+?\*|\[\[.+?\]\])')

def runs(p, text, size=None):
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith('**'):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith('[['):
            r = p.add_run(part[2:-2]); r.font.highlight_color = 7  # yellow: author check
        elif part.startswith('*'):
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
    return p

def para(text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, size=None, after=None):
    p = doc.add_paragraph()
    p.alignment = align
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.5)
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return runs(p, text, size)

def H(text, lvl=1):
    doc.add_heading(text, level=lvl)

def bullet(text):
    p = doc.add_paragraph(style='List Bullet')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return runs(p, text)

def caption(label, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(label); r.bold = True
    p2 = doc.add_paragraph()
    p2.paragraph_format.keep_with_next = True
    p2.paragraph_format.space_after = Pt(4)
    r = p2.add_run(title); r.italic = True

def note(text):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run('Note. '); r.italic = True; r.font.size = Pt(10)
    runs(p, text, size=10)

def set_cell_border(cell, **kwargs):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn('w:tcBorders'))
    if b is None:
        b = OxmlElement('w:tcBorders'); tcPr.append(b)
    for edge, val in kwargs.items():
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), val); el.set(qn('w:sz'), '8'); el.set(qn('w:space'), '0'); el.set(qn('w:color'), '000000')
        b.append(el)

def table(header, rows, widths=None, size=10, first_left=True):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, row in enumerate([header] + rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.text = ''
            p = c.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.first_line_indent = 0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (j == 0 and first_left) or not re.match(r'^[−\-+0-9.,–()%< ]+$', str(val) or 'x') else WD_ALIGN_PARAGRAPH.CENTER
            runs(p, str(val), size=size)
            if i == 0:
                for r in p.runs: r.bold = True
                set_cell_border(c, top='single', bottom='single')
            elif i == len(rows):
                set_cell_border(c, bottom='single')
            if widths:
                c.width = Inches(widths[j])
            if i < len(rows):
                p.paragraph_format.keep_with_next = True
        trPr = t.rows[i]._tr.get_or_add_trPr()
        cs = OxmlElement('w:cantSplit'); trPr.append(cs)
        if i == 0:
            th = OxmlElement('w:tblHeader'); trPr.append(th)
    if widths:
        for j, w in enumerate(widths):
            t.columns[j].width = Inches(w)
        grid = t._tbl.tblGrid
        for j, gc in enumerate(grid.findall(qn('w:gridCol'))):
            gc.set(qn('w:w'), str(int(widths[j] * 1440)))
    return t

def figure(path, label, title, width=6.3, notetext=None):
    caption(label, title)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = bool(notetext)
    p.add_run().add_picture(path, width=Inches(width))
    if notetext:
        note(notetext)

# ------------------------------------------------------------------ title page
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('Topics and Trends in Research Skills Development among Teachers and Academic Staff over Two Decades: A Bibliometric and BERTopic Analysis')
r.bold = True; r.font.size = Pt(15)
para('Panuwat Khemklad', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
para('[[Affiliation, ORCID and corresponding-author e-mail to be added]]', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
para('*Manuscript draft, 10 December 2026. Topic labels are provisional until the author completes the second-reader review (see Section 2.6.5). Text highlighted in yellow marks items for the author to confirm.*', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, size=10)

# ------------------------------------------------------------------ abstract
H('Abstract')
para('Research skills enable teachers and academic staff to inquire into their own practice, use evidence and contribute to knowledge, yet studies of how these skills are developed are scattered across school education, teacher education and higher education. This study mapped two decades of this literature by combining bibliometric analysis with BERTopic topic modelling. A Scopus search identified 796 records; after title-and-abstract screening against nine eligibility criteria, 180 journal articles published between 2007 and 2026 were analysed. Performance analysis and co-authorship networks addressed the contributing countries, institutions and collaborations (RQ1–RQ2). BERTopic, using sentence embeddings, UMAP, HDBSCAN and class-based TF-IDF, identified the research topics, their evolution and the emerging topics (RQ3–RQ5). Output grew by 17.4% a year, and 56% of the articles appeared in 2022–2026. The United Kingdom, the United States and Australia led in volume and citation impact, whereas the Philippines, Kazakhstan, China, Malaysia, Indonesia and Thailand produced most of the recent output. Collaboration was mainly domestic; international co-authorship rose from none in 2007–2011 to 25.7% of articles in 2022–2026, but the country network remained sparse, with the United States as its main hub. Five topics were identified: research capacity in teacher education (33.3%), research capacity building and publishing of academic staff (25.0%), action research and research engagement of teachers (16.7%), conceptualising and measuring research competence (15.6%), and digital research competence (9.4%). The field has shifted from institution- and system-level capacity building towards the competence of individual teachers; action research, the measurement of research competence and digital research competence are the rising topics. The findings indicate priorities for professional development, instrument validation and cross-national collaboration.', indent=False)
para('**Keywords:** research skills; research competence; research capacity building; teachers; academic staff; bibliometric analysis; BERTopic; topic modelling', indent=False)

# ------------------------------------------------------------------ 1 introduction (brief)
H('1. Introduction')
para('Teachers and academic staff are increasingly expected to engage with and in research: to inquire systematically into their teaching, to use evidence when making decisions, and, in higher education, to produce publishable research. Studies have approached this expectation from several directions, including the role of teacher education in developing teachers’ research capacity (Tatto, 2021), national programmes for building research capacity in teacher education (Murray et al., 2009; Oancea et al., 2021), strategies for building the research capacity of university faculty members (Huenneke et al., 2017) and the sources of research confidence among early career academics (Hemmings, 2012). Because this work is published across school education, teacher education, higher education and the health professions, it is difficult to see who produces it, how its contributors collaborate, and which themes have gained or lost attention over time.')
para('Bibliometric analysis describes the performance and collaboration structure of a research field (Donthu et al., 2021), and topic modelling identifies latent themes in large collections of text. BERTopic (Grootendorst, 2022) clusters documents on the basis of contextual sentence embeddings and is therefore suited to short texts such as abstracts. This study combines the two approaches to map research on the development of research skills among teachers and academic staff over two decades (2007–2026). It addresses five research questions (RQs) and their corresponding research objectives:')
for t in ['**RQ1.** Which countries/regions and institutions were major contributors to research on the research skills development of teachers and academic staff?',
          '**RQ2.** What were the scientific collaborations among the major contributors like?',
          '**RQ3.** In which research skills development topics was the Scopus research community interested?',
          '**RQ4.** How did these research topics evolve over time?',
          '**RQ5.** Which research skills development topics are emerging or rising, and what do they suggest for future research?']:
    bullet(t)
para('The corresponding objectives were to identify the major contributing countries, regions and institutions (RO1); to examine the collaborations among them (RO2); to identify the topics of interest to the research community (RO3); to investigate how these topics evolved (RO4); and to identify emerging and rising topics as a basis for future research (RO5). RQ5 is answered from observed changes in topic prevalence rather than by forecasting.')

# ------------------------------------------------------------------ 2 method
H('2. Method')
H('2.1 Research design', 2)
para('The study is a research synthesis that combines a bibliometric analysis (RQ1–RQ2) with latent topic modelling (RQ3–RQ5) of Scopus-indexed journal articles. Records were identified and screened following the PRISMA 2020 reporting guideline (Page et al., 2021), as far as it applies to a review without full-text appraisal. The unit of analysis is the journal article.')

H('2.2 Search strategy', 2)
para('The search was planned with the PICO framework. The population block covered teachers, lecturers, instructors, academic staff, faculty members and university teachers; the intervention block covered terms for improvement and capacity building; and the outcome block covered research skills, research competence and research capacity. Scopus was searched with the following string:')
p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(0.4); p.paragraph_format.line_spacing = 1.0
r = p.add_run('TITLE-ABS-KEY ( ( improv* OR develop* OR enhanc* OR program* OR train* OR empower* OR build* ) AND ( "research skill*" OR "research competenc*" OR "research capacit*" ) AND ( teacher* OR lecturer* OR instructor* OR "academic staff*" OR "faculty member*" OR "university teacher*" ) ) AND PUBYEAR > 2006 AND ( LIMIT-TO ( SRCTYPE , "j" ) ) AND ( LIMIT-TO ( DOCTYPE , "ar" ) ) AND ( LIMIT-TO ( LANGUAGE , "English" ) ) AND ( LIMIT-TO ( SUBJAREA , "SOCI" ) OR LIMIT-TO ( SUBJAREA , "PSYC" ) )')
r.font.name = 'Courier New'; r.font.size = Pt(9)
para('The string was refined over several iterations between August and November 2026: the intervention and population blocks were broadened, the period was extended from 2016 to 2006 onwards so that a two-decade evolution could be examined, and Psychology was added to the Social Sciences subject-area filter. The final export, retrieved on [[1 December 2026]], contained 796 records.')

H('2.3 Eligibility criteria', 2)
para('Table 1 lists the nine eligibility criteria. The population was defined as in-service teachers and academic staff, including school teachers, teacher educators, lecturers, professors and other university teaching staff. Studies of pre-service teachers or of students were excluded. The outcome had to be a research skill, competence, literacy, capability, proficiency, expertise or capacity.')
caption('Table 1', 'Eligibility criteria')
table(['Criterion', 'Inclusion', 'Exclusion'], [
    ['1. Population', 'In-service teachers (including head and mentor teachers, teacher educators and teacher-researchers) and academic staff (lecturers, professors, instructors, tutors and other university teaching staff)', 'Pre-service or student teachers; studies whose population is students'],
    ['2. Intervention/exposure', 'Any', '–'],
    ['3. Outcome', 'Research skills, competence, literacy, capability, proficiency, expertise or capacity; scholarly competence', 'Other outcomes'],
    ['4. Research design', 'Any', '–'],
    ['5. Publication type', 'Journal article', 'Other types'],
    ['6. Publication period', '2006 to the present', '–'],
    ['7. Subject area', 'Social Sciences; Psychology', 'Other areas'],
    ['8. Language', 'English', 'Other languages'],
    ['9. Data completeness', 'Title and abstract available', 'No abstract'],
], widths=[1.5, 3.0, 2.0])

H('2.4 Screening', 2)
para('Criteria 5, 6, 8 and 9 were checked from the Scopus metadata, and criterion 7 was applied by the search filter. Duplicates were identified by exact and fuzzy title matching (similarity above 0.90) and by DOI. Criteria 1 and 3 were judged on the meaning of each title and abstract and rated Pass, Unclear or Fail. A record was included when both were rated Pass and excluded when either was rated Fail. Screening was assisted by a large language model, and every decision was verified by the author. Records first rated Unclear were resolved on the title and abstract, because no full-text screening stage was planned: a record was included when the abstract reported the research competence, skills, literacy or capacity of eligible staff, including as one dimension of a broader competence framework or as a reported need or gain, and excluded when the outcome was limited to research attitudes, motivation, use, identity, culture or productivity, or when the sample was not predominantly in-service teachers or academic staff.')
para('Of the 796 records, one duplicate and one record without an abstract were removed. Of the 794 records screened, 614 were excluded (population 339; outcome 159; both 116) and 180 were included (Figure 1). Ninety records first rated Unclear were resolved in this way (38 included, 52 excluded).')
figure(OUT + 'figures/Fig1_PRISMA_flow.png', 'Figure 1', 'Flow of records through identification and screening', width=5.6)

H('2.5 Bibliometric analysis (RQ1–RQ2)', 2)
para('The 180 records were analysed in Python with pandas and networkx. The country of each author affiliation was taken from the last element of the Scopus affiliation string, and countries were grouped into United Nations M49 sub-regions. Parent institutions were extracted by rule and harmonised with a manual dictionary of variant names (390 affiliation strings were mapped to 287 institutions); every mapping was logged for checking. Contribution (RQ1) was described by the number of documents under full counting, fractional counting, total citations, citations per paper and the h-index within the corpus.')
para('Collaboration (RQ2) was described by the number of authors per article, the collaboration index and the degree of collaboration; by collaboration type (single-authored, intra-institutional, domestic inter-institutional and international); and by single-country and multiple-country publications (SCP and MCP) according to the country of the corresponding author, following the bibliometrix convention (Aria & Cuccurullo, 2017). Country and institution co-authorship networks were built following the VOSviewer convention (van Eck & Waltman, 2010), in which link strength is the number of co-authored documents. Clusters were identified with the Louvain algorithm (Blondel et al., 2008), and betweenness centrality was computed for countries. The one article in press dated 2027 was coded as 2026. Four five-year periods were used throughout: 2007–2011 (n = 20), 2012–2016 (n = 27), 2017–2021 (n = 32) and 2022–2026 (n = 101).')

H('2.6 Topic modelling with BERTopic (RQ3–RQ5)', 2)
H('2.6.1 Corpus and text preparation', 3)
para('Each document combined the title, abstract and author keywords of one article (median length 215 words). Copyright and publisher statements were removed from 172 abstracts, together with structured-abstract headings. Two text streams were prepared. The embedding stream kept natural text, without lowercasing, stop-word removal or lemmatisation, because sentence-embedding models rely on complete sentences. The representation stream, used only to describe topics, was lowercased; multiword terms such as *research skill*, *research competence*, *research capacity*, *research literacy*, *action research*, *teacher education* and *higher education* were joined into single tokens; and stop words were removed. The stop-word list (847 forms) combined the scikit-learn English list with publisher boilerplate, academic boilerplate and the search terms themselves (for example *research*, *teacher* and *education*). Verbs of improvement such as *enhance*, *improve* and *foster* were retained. Unigrams and bigrams occurring in at least two documents and in no more than 90% of documents formed the vocabulary.')
H('2.6.2 Model specification and tuning', 3)
para('BERTopic (Grootendorst, 2022; version 0.17.4) was run in four steps. Documents were embedded with the all-mpnet-base-v2 sentence-transformer (Reimers & Gurevych, 2019); embeddings were reduced to five dimensions with UMAP (McInnes et al., 2018; cosine metric, minimum distance 0.0); the reduced embeddings were clustered with HDBSCAN (Campello et al., 2013); and each cluster was described with class-based TF-IDF (c-TF-IDF) terms, supplemented by KeyBERT-inspired and maximal marginal relevance representations. A grid of 36 configurations was evaluated (UMAP neighbours 5, 10 or 15; HDBSCAN minimum cluster size 5, 6, 8 or 10; minimum samples 2, 3 or 5). Each configuration was scored on NPMI and C_V coherence (Röder et al., 2015), topic diversity and the share of outlier documents. The five best configurations were refitted with ten random seeds, and the configuration with the highest mean adjusted Rand index (ARI) across seeds among those yielding a median of 6 to 12 topics was selected (15 neighbours, minimum cluster size 6, minimum samples 2). The seed whose solution agreed best with the other nine was used. HDBSCAN left 22 documents (12.2%) as outliers; they were reassigned to the nearest topic by embedding similarity (threshold 0.4).')
H('2.6.3 Selecting the number of topics', 3)
para('The selected model produced ten topics, several of which were unstable across seeds. The solution was therefore reduced to the five topics that were recovered (Jaccard overlap of at least 0.5) in at least eight of ten new seed runs. The documents of the other five topics (75 documents) were reassigned to the retained topic with the most similar centroid, and topic terms were recomputed. The final five-topic solution had an NPMI of −0.078, a C_V of 0.407 and a topic diversity of 0.98.')
H('2.6.4 Temporal analysis', 3)
para('For RQ4, the share of each topic was computed within each of the four periods. For RQ5, three indicators were used: the change in a topic’s share between 2007–2021 and 2022–2026 (in percentage points); the mean publication year of its documents; and the incidence rate ratio (IRR) per decade from a Poisson regression of the annual number of the topic’s documents on year, with the logarithm of the total annual output as an offset. The IRR therefore expresses growth relative to the growth of the whole field. Topics were placed in a prevalence-by-growth quadrant divided at the medians. Topics were also cross-tabulated with the first author’s region, the setting (school, higher education, or mixed and unclear, coded from the title and abstract) and the collaboration type, to link RQ3 with RQ1 and RQ2.')
H('2.6.5 Topic labelling and validation', 3)
para('Topic labels and short descriptions were drafted by a large language model from each topic’s top terms and its five most representative abstracts, and were then reviewed by the author as second reader. [[The labels reported here are provisional until this review is complete; the number of labels revised will be reported.]] Stability was assessed by refitting the final configuration with ten new seeds and with two alternative embedding models (BGE-base and SPECTER2). As a robustness check, the topics were compared with those of a latent Dirichlet allocation (LDA) model with four topics fitted to the same corpus.')

# ------------------------------------------------------------------ 3 results
H('3. Results')
H('3.1 Overview of the corpus', 2)
para('The 180 articles were published in 118 journals by 478 authors from 57 countries and 287 institutions (Table 2). They received 1,920 citations in total (mean 10.67 per article; median 4.5), and the corpus h-index was 23. Output was low and stable until 2021 and then increased sharply: 101 articles (56.1%) appeared in 2022–2026, with a peak of 28 articles in 2024 (Figure 2). The annual growth rate over 2007–2026 was 17.4%.')
caption('Table 2', 'Main characteristics of the corpus')
table(['Indicator', 'Value'], [
    ['Timespan', '2007–2026 (one article in press dated 2027)'],
    ['Journal articles', '180'], ['Sources (journals)', '118'],
    ['Annual growth rate, 2007–2026', '17.4%'],
    ['Total citations (mean; median per article)', '1,920 (10.67; 4.5)'], ['h-index of the corpus', '23'],
    ['Authors', '478'], ['Single-authored articles', '38 (21.1%)'], ['Mean authors per article', '2.94'],
    ['Collaboration index; degree of collaboration', '3.46; 0.79'],
    ['Countries; institutions', '57; 287'], ['Articles with international co-authorship', '36 (20.0%)'],
], widths=[3.3, 3.0])
figure(BIB + 'F1_annual_production.png', 'Figure 2', 'Annual number of articles and citations, 2007–2027', width=5.8)

H('3.2 RQ1: Major contributing countries, regions and institutions', 2)
para('Contribution was concentrated in a few countries (Table 3, Figure 3). The United Kingdom contributed most articles (27; 15.0%), followed by the United States (19), Australia (16) and the Philippines (16). These three Anglophone countries also had the highest citation impact among the top contributors (citations per paper 15.9–20.1). The Philippines matched Australia in volume but had a much lower citation impact (5.3), as did the other Asian contributors whose output began after 2015. At regional level, South-eastern Asia (39 articles) and Northern Europe (37) were the largest contributors, followed by Northern America (20), Oceania (17) and Western Asia (16); Northern America (23.8) and Oceania (19.9) had the highest citations per paper.')
caption('Table 3', 'The ten most productive countries')
table(['Rank', 'Country', 'Articles', 'Share (%)', 'Citations', 'Citations per paper', 'h-index', 'MCP ratio'], [
    ['1', 'United Kingdom', '27', '15.0', '430', '15.9', '13', '0.17'],
    ['2', 'United States', '19', '10.6', '350', '18.4', '7', '0.29'],
    ['3', 'Australia', '16', '8.9', '321', '20.1', '10', '0.07'],
    ['4', 'Philippines', '16', '8.9', '84', '5.3', '5', '0.07'],
    ['5', 'China', '9', '5.0', '42', '4.7', '3', '0.57'],
    ['6', 'Kazakhstan', '9', '5.0', '39', '4.3', '4', '0.12'],
    ['7', 'Malaysia', '8', '4.4', '47', '5.9', '4', '0.33'],
    ['8', 'Netherlands', '7', '3.9', '111', '15.9', '5', '0.00'],
    ['9', 'Spain', '6', '3.3', '78', '13.0', '4', '0.50'],
    ['10', 'Norway', '6', '3.3', '70', '11.7', '4', '0.00'],
], widths=[0.5, 1.4, 0.7, 0.7, 0.8, 0.9, 0.7, 0.7])
note('Articles are counted in full: an article is credited once to every country on it. Thailand and Indonesia also had six articles each. MCP ratio = share of multiple-country publications among articles whose corresponding author is from the country.')
figure(BIB + 'F2_top_countries_scp_mcp_citations.png', 'Figure 3', 'Most productive countries: single- and multiple-country publications and citations')
para('The geography of the field changed over time (Figure 4). Before 2017 the field was dominated by the United Kingdom, Australia and the United States; the United Kingdom alone contributed 11 of the 20 articles of 2007–2011. In 2022–2026 most new output came from the Philippines (11 articles), Kazakhstan (9), China (8), Malaysia (7), Indonesia and Thailand, while the United States (9) remained a steady contributor.')
figure(BIB + 'F4_top_countries_by_period.png', 'Figure 4', 'Articles of the ten most productive countries by period', width=5.6)
para('Institutional output was highly dispersed: 287 institutions contributed, but only 42 contributed two or more articles and none contributed more than six (Table 4). The leading institutions were the University of East London (6 articles), Liverpool John Moores University (5), University College London (5), the University of Glasgow (4) and K. Zhubanov Aktobe Regional University in Kazakhstan (4). The British institutions owed their position mainly to one research capacity-building programme in teacher education active between 2008 and 2013, whereas the Kazakh institutions contributed through a regional consortium active from 2022.')
caption('Table 4', 'Institutions with at least four articles, and selected institutions with three')
table(['Institution', 'Country', 'Articles', 'Citations', 'Active years'], [
    ['University of East London', 'United Kingdom', '6', '115', '2008–2019'],
    ['Liverpool John Moores University', 'United Kingdom', '5', '103', '2008–2013'],
    ['University College London', 'United Kingdom', '5', '103', '2008–2026'],
    ['University of Glasgow', 'United Kingdom', '4', '112', '2008–2013'],
    ['K. Zhubanov Aktobe Regional University', 'Kazakhstan', '4', '18', '2022–2025'],
    ['University of Málaga', 'Spain', '3', '72', '2020–2024'],
    ['Amsterdam University of Applied Sciences', 'Netherlands', '3', '45', '2013–2021'],
    ['Queensland University of Technology', 'Australia', '3', '43', '2014–2021'],
    ['University of Manchester', 'United Kingdom', '3', '39', '2009–2013'],
    ['University of Cambridge', 'United Kingdom', '3', '38', '2008–2024'],
], widths=[2.6, 1.3, 0.7, 0.8, 1.1])
note('Seventeen institutions had three or more articles; the full list is given in the supplementary tables.')

H('3.3 RQ2: Scientific collaboration among major contributors', 2)
para('Articles had a mean of 2.94 authors, and 79% were multi-authored. Collaboration intensified over time but remained mostly domestic (Table 5, Figure 5). Single authorship fell from 40.0% of articles in 2007–2011 to 10.9% in 2022–2026, and international co-authorship rose from none to 25.7%. Across the whole period, domestic inter-institutional collaboration was the most common type (34.4%).')
caption('Table 5', 'Collaboration type by period (percentage of the period’s articles)')
table(['Period', 'n', 'Single-authored', 'Intra-institutional', 'Domestic inter-institutional', 'International'], [
    ['2007–2011', '20', '40.0', '10.0', '50.0', '0.0'],
    ['2012–2016', '27', '29.6', '25.9', '33.3', '11.1'],
    ['2017–2021', '32', '34.4', '25.0', '25.0', '15.6'],
    ['2022–2026', '101', '10.9', '28.7', '34.7', '25.7'],
    ['All', '180', '21.1', '25.6', '34.4', '18.9'],
], widths=[1.1, 0.5, 1.1, 1.2, 1.4, 1.0])
note('The categories are mutually exclusive. Two single-authored articles whose author held affiliations in two countries are counted as single-authored here but as multiple-country publications in Table 2.')
figure(BIB + 'F5_collaboration_type_by_period.png', 'Figure 5', 'Collaboration type by period', width=5.8)
para('Most of the major contributors published mainly through national teams (Table 3). The MCP ratio was highest for China (0.57), Spain (0.50), Thailand (0.50), Malaysia (0.33) and the United States (0.29), and low for the United Kingdom (0.17), Kazakhstan (0.12), Australia (0.07) and the Philippines (0.07); the Netherlands and Norway had no multiple-country publications as corresponding-author countries.')
para('The country co-authorship network was sparse and fragmented (Figure 6). Thirty-nine of the 57 countries had at least one international link (41 links; density 0.055; seven components). No pair of countries had co-authored more than two articles. The United States was the main hub, with 11 partners and the highest betweenness centrality (0.25), connecting an Anglophone group with Asian partners. The United Kingdom (six partners, including Kazakhstan, Australia, Spain and the United States) and China (six partners, including Thailand, Malaysia, Australia and the United States) were the next most connected countries. The Louvain algorithm separated an Anglo-European, Central Asian and Ibero-American cluster around the United Kingdom, an Asia-Pacific cluster around Australia and Malaysia, a United States-centred cluster, an East and Southeast Asian cluster around China, Thailand and the Philippines, and a Nordic cluster. Among the ten most productive countries, direct ties were few: the strongest was United Kingdom–Kazakhstan (two articles), and the Philippines, the Netherlands and Norway had no co-authored article with any other top-ten country.')
figure(BIB + 'F6_country_coauthorship_network.png', 'Figure 6', 'Country co-authorship network', notetext='Node size is proportional to the number of articles, and line width to the number of co-authored articles. Colours show Louvain clusters.')
para('The institution network (226 linked institutions, 286 links, 72 components) showed the same pattern. Only 26% of institutional links crossed a national border. The largest component (25 institutions) was the British teacher-education research capacity-building network, linked to KU Leuven and to Kazakh institutions. The other dense groups were national or regional consortia in Kazakhstan, Russia, Tanzania, Indonesia, the Netherlands, Israel and the Nordic countries.')

H('3.4 RQ3: Research topics', 2)
para('BERTopic identified five topics (Table 6, Figure 7). Two broad topics concerned the building of research capacity in institutions and systems, and three concerned the research competence of individual teachers.')
caption('Table 6', 'Topics identified by BERTopic (labels provisional)')
table(['Topic', 'n (%)', 'Top c-TF-IDF terms', 'Mean year', 'Mean citations', 'Example studies'], [
    ['K4 Research capacity in teacher education and a research-rich teaching profession', '60 (33.3)', 'teacher education, teacher educator, practice, research literacy, teaching, research capacity, school', '2018.9', '11.4', 'Murray et al. (2009); Christie & Menter (2009); White et al. (2021)'],
    ['K1 Research capacity building, mentoring and publishing of academic staff in higher education', '45 (25.0)', 'faculty, academic, universities, staff, higher education, lecturers, mentorship, productivity', '2018.0', '18.5', 'Hemmings (2012); Huenneke et al. (2017); Kuzembayeva et al. (2024)'],
    ['K2 Action research and research engagement of school and language teachers', '30 (16.7)', 'action research, professional development, mentoring, program, science, writing, EFL', '2022.2', '4.8', 'Prabandari et al. (2024); Berikkhanova et al. (2023); Pinninti (2025)'],
    ['K3 Conceptualising and measuring teachers’ research competence', '28 (15.6)', 'research competence, competence, factor, scientific, competency, validity, secondary', '2022.5', '5.0', 'Abella et al. (2024); Chura-Quispe et al. (2024)'],
    ['K5 Digital research competence of university teachers', '17 (9.4)', 'digital, technology, digital research skill, information, ICT, training, virtual', '2022.9', '6.9', 'Guillén-Gámez et al. (2020); Suyo-Vega et al. (2022)'],
], widths=[1.9, 0.65, 1.7, 0.55, 0.65, 1.35], size=9)
note('Topics are ordered by size. Labels were drafted by a large language model and are subject to the author’s review. Example studies are among the documents closest to the topic centroid or the most cited documents of the topic.')
figure(BT + 'F1_topic_prevalence.png', 'Figure 7', 'Prevalence of the five topics', width=5.3)
para('**K4, research capacity in teacher education** (60 articles), was the largest topic. It covers the research capacity of teacher educators and of teacher-education institutions, including national capacity-building programmes (Christie & Menter, 2009; Murray et al., 2009), teacher educators as practitioner researchers and research supervisors (Willemse et al., 2016), and the aim of a research-rich teaching profession (White et al., 2021). In the ten-topic solution this topic was divided into practitioner research and supervision on the one hand and system-level capacity building on the other.')
para('**K1, research capacity building, mentoring and publishing of academic staff** (45 articles), concerns institutional programmes, mentoring, writing retreats and other support for the research capacity and productivity of faculty members, including medical and nursing faculty (Hemmings, 2012; Huenneke et al., 2017; Jackson, 2009; Kuzembayeva et al., 2024). It was the most cited topic (mean 18.5 citations per article) and contains the most cited article of the corpus (Cook & Steinert, 2013).')
para('**K2, action research and research engagement of teachers** (30 articles), addresses in-service teachers’ competence in and experience of action research, often among teachers of English as a foreign language (Pinninti, 2025; Prabandari et al., 2024), and its integration into teacher-education universities (Berikkhanova et al., 2023).')
para('**K3, conceptualising and measuring research competence** (28 articles), concerns the components of teachers’ research competence and the development and validation of instruments to assess it, mostly among school teachers (Abella et al., 2024; Chura-Quispe et al., 2024).')
para('**K5, digital research competence** (17 articles), the smallest topic, concerns university teachers’ skills in using digital technologies and information resources for research, and training delivered in virtual mode (Guillén-Gámez et al., 2020; Suyo-Vega et al., 2022; Victoria-Maldonado et al., 2024).')
para('The topics differed in setting and origin (Figure 8). K1 was almost entirely a higher-education topic (38 of 45 articles), whereas K3 was the most school-based topic (13 of 28). European first authors concentrated on K4 (31 of 58 European articles), East and Southeast Asian first authors on K2 and K3 (13 articles each of 43), and North American and Sub-Saharan African first authors on K1 (11 of 16 and 7 of 8 articles). International co-authorship was most common in K5 (7 of 17 articles) and K2 (9 of 30), and least common in K1 and K4, which were mainly domestic or single-authored.')
figure(BT + 'F4_topics_by_region.png', 'Figure 8', 'Topics by region of the first author', width=6.0)

H('3.5 RQ4: Evolution of the topics', 2)
para('The topic structure changed markedly over the two decades (Table 7, Figure 9). In 2007–2011 the two capacity-building topics, K4 and K1, accounted for 95% of the articles, and in 2017–2021 they still accounted for 75%. In 2022–2026 their combined share fell to 43%, and the remaining 57% concerned the competence of individual teachers: action research and research engagement (K2), measurement of research competence (K3) and digital research competence (K5). Because the period 2007–2011 includes only 20 articles, its shares are less precise than those of later periods.')
caption('Table 7', 'Share of each topic within each period (%)')
table(['Topic', '2007–2011 (n = 20)', '2012–2016 (n = 27)', '2017–2021 (n = 32)', '2022–2026 (n = 101)'], [
    ['K1 Faculty research capacity and publishing', '40.0', '40.7', '25.0', '17.8'],
    ['K2 Teachers’ action research and engagement', '5.0', '14.8', '6.2', '22.8'],
    ['K3 Measuring research competence', '0.0', '11.1', '12.5', '20.8'],
    ['K4 Teacher-education research capacity', '55.0', '29.6', '50.0', '24.8'],
    ['K5 Digital research competence', '0.0', '3.7', '6.2', '13.9'],
], widths=[2.5, 1.0, 1.0, 1.0, 1.0])
figure(BT + 'F2_topic_share_by_period.png', 'Figure 9', 'Share of each topic by period')
para('The terms that characterised each topic also shifted. In 2007–2011, K4 was described by *research capacity building* and K1 by *junior faculty* and *medical*; in 2022–2026, K4 was described by *research literacy* and K1 by *mentorship* and *mentees*, while K2 was characterised by *action research skills* and *professional development*, and K5 by *digital research skill* and *training*.')

H('3.6 RQ5: Emerging and rising topics', 2)
para('Three topics were rising (Table 8, Figure 10). Action research and research engagement (K2) and the measurement of research competence (K3) grew significantly faster than the field as a whole (IRR per decade 2.42 and 2.77, *p* = .042 and .031). Digital research competence (K5) had the most recent mean publication year (2022.9) and the largest IRR (3.69), but the estimate was imprecise and lay at the conventional significance boundary (*p* = .051); it is best described as an emerging topic. Faculty research capacity and publishing (K1) declined significantly in relative terms (IRR 0.52, *p* = .009), although it remained the most cited topic, and research capacity in teacher education (K4) showed a non-significant relative decline (IRR 0.68, *p* = .075).')
caption('Table 8', 'Growth indicators of the five topics')
table(['Topic', 'Share 2007–2021 (%)', 'Share 2022–2026 (%)', 'Change (pp)', 'Mean year', 'IRR per decade (95% CI)', 'p', 'Quadrant'], [
    ['K2 Action research and engagement', '8.9', '22.8', '+13.9', '2022.2', '2.42 (1.03–5.66)', '.042', 'Established and growing'],
    ['K3 Measuring research competence', '8.9', '20.8', '+11.9', '2022.5', '2.77 (1.10–6.97)', '.031', 'Emerging'],
    ['K5 Digital research competence', '3.8', '13.9', '+10.1', '2022.9', '3.69 (1.00–13.67)', '.051', 'Emerging'],
    ['K1 Faculty research capacity', '34.2', '17.8', '−16.4', '2018.0', '0.52 (0.32–0.85)', '.009', 'Established, declining share'],
    ['K4 Teacher-education research capacity', '44.3', '24.8', '−19.6', '2018.9', '0.68 (0.44–1.04)', '.075', 'Established, declining share'],
], widths=[1.6, 0.65, 0.65, 0.6, 0.6, 1.1, 0.45, 1.05], size=9)
note('pp = percentage points. IRR = incidence rate ratio from a Poisson regression of the topic’s annual count on year, with log total annual output as offset; values above 1 indicate growth faster than the field. Quadrants are divided at the median prevalence and median change in share.')
figure(BT + 'F3_prevalence_growth_quadrant.png', 'Figure 10', 'Prevalence and growth of the five topics', width=5.3)

H('3.7 Stability and robustness of the topic solution', 2)
para('Across ten new seeds, the five-topic solution was reproduced with a mean ARI of 0.57 (range 0.47–0.62) and a mean normalised mutual information of 0.64. All five topics were recovered (Jaccard overlap of at least 0.5) in at least nine of ten runs: K1, K2 and K5 in all ten, and K3 and K4 in nine. Agreement was lower with other embedding models (ARI 0.33 with BGE and 0.42 with SPECTER2), so the exact topic boundaries depend on the embedding model. In the LDA robustness check, four of the five BERTopic topics had a clear LDA counterpart (faculty capacity, action research, measurement of competence and teacher-education capacity; Cramér’s V = 0.48), and the digital research competence topic was detected only by BERTopic. Both models agreed that action research and measurement were rising and that teacher-education capacity was declining; the decline of faculty capacity building was observed in BERTopic but not in LDA and should therefore be interpreted with caution. Retaining or removing the verbs of improvement in the stop-word list did not change the top ten terms of any BERTopic topic.')

# ------------------------------------------------------------------ 4 discussion
H('4. Discussion')
H('4.1 A field that originated in Anglophone countries and is now expanding in Asia', 2)
para('The results for RQ1 show a field whose foundations were laid in a few Anglophone countries and whose recent growth has come mainly from Asia. The early dominance of the United Kingdom reflects one coordinated effort: a national research capacity-building programme in teacher education that generated a cluster of articles between 2008 and 2013 (Christie & Menter, 2009; Munn, 2008; Murray et al., 2009). Its institutions still lead the institutional ranking more than a decade later. The newer contributors, notably the Philippines, Kazakhstan, China, Malaysia, Indonesia and Thailand, now produce most of the output but receive fewer citations. Part of this difference reflects the shorter time in which recent articles could be cited, because citations per paper were not normalised for age; part may also reflect the journals in which these articles appear. Either way, the topics that are growing are being developed largely by contributors whose work is not yet widely cited.')
para('The link between geography and topic suggests that the questions asked depend on the national context. European research concentrated on teacher education as a system, research from North America and Sub-Saharan Africa on the capacity and productivity of university faculty, and research from East and Southeast Asia on school teachers’ action research and on assessing their research competence (Abella et al., 2024; Prabandari et al., 2024). The expansion of the field in Asia therefore brought not only more articles but also a different focus: the research competence of individual classroom teachers.')
H('4.2 Collaboration that is increasing but remains national', 2)
para('The results for RQ2 show that collaboration has become the norm, since single authorship fell to about one article in ten, but that it is organised mainly within countries. The international network is held together by a few countries, principally the United States, and the most productive countries seldom write together. The institutional network consists of programme-based or regional consortia rather than enduring cross-border partnerships. This pattern limits the exchange of instruments and intervention designs between the Anglophone countries that established the field and the Asian countries that are now expanding it. The topics with the highest share of international co-authorship, digital research competence and action research, are also among the rising topics, which suggests that cross-national work is concentrated where the field is developing.')
H('4.3 From building institutional capacity to developing individual competence', 2)
para('The central finding for RQ3 and RQ4 is a shift in the level at which research skills are addressed. Until 2021 most studies examined capacity building in institutions and systems: university-wide programmes, mentoring schemes and national initiatives in teacher education (Huenneke et al., 2017; Murray et al., 2009; Oancea et al., 2021). Since 2022 the majority of studies have examined the competence of individual teachers: how they develop it through action research, how it can be defined and measured, and how it extends into the digital domain. The rise of instrument development and validation (Chura-Quispe et al., 2024) indicates that the field is moving from advocating research capacity towards specifying and measuring it, which is a precondition for evaluating interventions. The growth of digital research competence (Guillén-Gámez et al., 2020; Suyo-Vega et al., 2022) reflects the increasing digital mediation of research work.')
para('The older capacity-building topics have not disappeared. Faculty research capacity building remains the most cited topic, and teacher-education research capacity remains the largest. Their declining share reflects the rapid growth of the newer topics rather than an absolute decrease in output. The relative decline of faculty capacity building was also less certain than the other trends, because the LDA robustness check did not reproduce it.')
H('4.4 Emerging and rising topics', 2)
para('For RQ5, the evidence identifies action research and the measurement of research competence as established and rising topics, and digital research competence as an emerging one. These conclusions rest on modest numbers: the digital topic contains 17 articles, and the confidence intervals of all growth estimates are wide. The trends are therefore best read as signals of where research attention is moving, not as forecasts.')

# ------------------------------------------------------------------ 5 implications
H('5. Implications')
para('The findings have several practical uses for policymakers, institutions, teacher educators and researchers.')
for t in [
    '**Design of professional development.** The rise of action research indicates that practice-based inquiry is now a common route through which in-service teachers develop research skills. Professional development programmes can build on this by combining action research projects with mentoring and support for writing, the strategies that dominate the faculty capacity-building literature.',
    '**Assessment and evaluation of research competence.** The growth of the measurement topic means that instruments are increasingly available for diagnosing needs and evaluating programmes. Institutions and evaluators can use validated instruments as baselines and outcome measures, provided that the instruments have been validated for the population and context in which they are used.',
    '**Digital research competence.** Teacher education and faculty development programmes should include the digital dimension of research work, such as information retrieval, data management and digital tools for analysis and dissemination, which has emerged as a distinct topic in recent studies.',
    '**Research capacity policy at system level.** The British programme of 2008–2013 shows that a coordinated national initiative can produce a sustained body of work and a durable institutional network. Countries that are now expanding their research on this topic, including Thailand, may consider similar coordinated initiatives rather than isolated institutional projects.',
    '**International collaboration.** The sparse international network and the few links among the most productive countries point to opportunities for partnerships that pair the established Anglophone contributors with the growing Asian contributors, particularly for the cross-cultural validation of instruments and for multi-site evaluation of interventions.',
    '**Methodological use.** The combined bibliometric and BERTopic workflow, with its stability checks and model triangulation, can be reused to map other areas of educational research, and the documented procedures support the replication and updating of this review.',
]:
    bullet(t)

# ------------------------------------------------------------------ 6 limitations & future research
H('6. Limitations and Directions for Future Research')
H('6.1 Limitations', 2)
para('The corpus was limited to English-language journal articles indexed in Scopus in the Social Sciences and Psychology, so studies in other languages, databases, subject areas and publication types were not included. Screening was conducted on titles and abstracts only, with the assistance of a large language model and verification by one author, and without full-text assessment. The corpus is small (180 articles, only 20 of them from 2007–2011), which widens the uncertainty of period shares and growth estimates; the year 2026 was also incomplete at the time of retrieval. Topic boundaries depended on the embedding model, and the topic labels are provisional until reviewed. Setting was coded from titles and abstracts, and 56 articles could not be classified. Citation counts were not normalised for publication age, which disadvantages recent articles and therefore the newer contributors.')
H('6.2 Directions for future research', 2)
for t in [
    '**Measurement research.** Cross-cultural validation and measurement invariance testing of research competence instruments, so that scores can be compared across countries, school and university settings, and career stages.',
    '**Evaluation of interventions.** Longitudinal, quasi-experimental and experimental evaluations of action research, mentoring and digital training programmes, using validated measures of research competence rather than self-reported confidence alone, and examining whether gains are sustained.',
    '**Digital research competence.** Conceptual frameworks and instruments for digital research competence, including the competences required to use emerging digital and artificial intelligence tools responsibly in research.',
    '**Under-represented contexts.** Studies from regions that are under-represented in the corpus, notably Africa, Latin America and South Asia, and studies in Thailand, which contributed six articles, to examine how national policy shapes the development of research skills.',
    '**Outcomes beyond the teacher.** Research linking teachers’ research competence to changes in teaching practice and student learning, which did not emerge as a distinct topic in the corpus.',
    '**Methodological extensions.** Replication with Web of Science, ERIC and non-English sources; full-text screening; independent double coding of topic labels; and dynamic topic models to trace the internal evolution of the large teacher-education topic.',
]:
    bullet(t)

# ------------------------------------------------------------------ 7 conclusion
H('7. Conclusion')
para('Over two decades, research on the development of research skills among teachers and academic staff has grown rapidly, broadened from a few Anglophone countries to a wider set of Asian contributors, and shifted its focus from building institutional and system capacity to developing, measuring and digitally extending the competence of individual teachers. Collaboration has intensified but remains largely national. Action research, the measurement of research competence and digital research competence are the topics on which future research and practice are most likely to build.')

# ------------------------------------------------------------------ declarations
H('Declaration of Generative AI Use')
para('A large language model (Claude, Anthropic) assisted with title-and-abstract screening, the drafting of topic labels and the drafting of this manuscript. The author verified all screening decisions, [[reviewed the topic labels]] and takes full responsibility for the content.', indent=False)
H('Data Availability')
para('The screening workbook, analysis notebooks, tables, figures and network files are available from the author [[or in a public repository to be specified]].', indent=False)

# ------------------------------------------------------------------ references
H('References')
refs = [
    'Abella, J. Y., Cadorna, E. A., Taban, J. G., & Ramirez, L. V. (2024). An assessment of Filipino public school teachers’ research competence: A basis for an enhancement professional development programme. *International Journal of Learning, Teaching and Educational Research, 23*(12), 258–278. https://doi.org/10.26803/ijlter.23.12.14',
    'Aria, M., & Cuccurullo, C. (2017). bibliometrix: An R-tool for comprehensive science mapping analysis. *Journal of Informetrics, 11*(4), 959–975. https://doi.org/10.1016/j.joi.2017.08.007',
    'Berikkhanova, A., Sapargaliyeva, B., Ibraimova, Z., Sarsenbayeva, L., Assilbayeva, F., Baidildinova, D., & Wilson, E. (2023). Conceptualising the integration of action research into the practice of teacher education universities in Kazakhstan. *Education Sciences, 13*(10), Article 1034. https://doi.org/10.3390/educsci13101034',
    'Blondel, V. D., Guillaume, J.-L., Lambiotte, R., & Lefebvre, E. (2008). Fast unfolding of communities in large networks. *Journal of Statistical Mechanics: Theory and Experiment, 2008*(10), P10008. https://doi.org/10.1088/1742-5468/2008/10/P10008',
    'Campello, R. J. G. B., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. In J. Pei, V. S. Tseng, L. Cao, H. Motoda, & G. Xu (Eds.), *Advances in knowledge discovery and data mining: PAKDD 2013* (Lecture Notes in Computer Science, Vol. 7819, pp. 160–172). Springer. https://doi.org/10.1007/978-3-642-37456-2_14',
    'Christie, D., & Menter, I. (2009). Research capacity building in teacher education: Scottish collaborative approaches. *Journal of Education for Teaching, 35*(4), 337–354. https://doi.org/10.1080/02607470903220414',
    'Chura-Quispe, G., Laura-De-la-Cruz, B. D., Caballero, P. R. M. N., Chura, E. C. S., & Orihuela, H. O. G. T. (2024). Design and validation of the scientific-research skills questionnaire for basic education teachers. *Qubahan Academic Journal, 4*(3), 347–363. https://doi.org/10.48161/qaj.v4n3a909',
    'Cook, D. A., & Steinert, Y. (2013). Online learning for faculty development: A review of the literature. *Medical Teacher, 35*(11), 930–937. https://doi.org/10.3109/0142159X.2013.827328',
    'Donthu, N., Kumar, S., Mukherjee, D., Pandey, N., & Lim, W. M. (2021). How to conduct a bibliometric analysis: An overview and guidelines. *Journal of Business Research, 133*, 285–296. https://doi.org/10.1016/j.jbusres.2021.04.070',
    'Grootendorst, M. (2022). *BERTopic: Neural topic modeling with a class-based TF-IDF procedure* (arXiv:2203.05794). arXiv. https://doi.org/10.48550/arXiv.2203.05794',
    'Guillén-Gámez, F. D., Ruiz-Palmero, J., Sánchez-Rivas, E., & Colomo-Magaña, E. (2020). ICT resources for research: An ANOVA analysis on the digital research skills of higher education teachers comparing the areas of knowledge within each gender. *Education and Information Technologies, 25*(5), 4575–4589. https://doi.org/10.1007/s10639-020-10176-6',
    'Hemmings, B. (2012). Sources of research confidence for early career academics: A qualitative study. *Higher Education Research and Development, 31*(2), 171–184. https://doi.org/10.1080/07294360.2011.559198',
    'Huenneke, L. F., Stearns, D. M., Martinez, J. D., & Laurila, K. (2017). Key strategies for building research capacity of university faculty members. *Innovative Higher Education, 42*(5–6), 421–435. https://doi.org/10.1007/s10755-017-9394-y',
    'Jackson, D. (2009). Mentored residential writing retreats: A leadership strategy to develop skills and generate outcomes in writing for publication. *Nurse Education Today, 29*(1), 9–15. https://doi.org/10.1016/j.nedt.2008.05.018',
    'Kuzembayeva, G., Idrissov, S., Tashmukhambetov, B., Jumagaliyeva, U., & Maydangalieva, Z. (2024). Capacity building of early career researchers through the mentoring program in Kazakhstan. *Journal of Social Studies Education Research, 15*(5), 266–296.',
    'McInnes, L., Healy, J., & Melville, J. (2018). *UMAP: Uniform manifold approximation and projection for dimension reduction* (arXiv:1802.03426). arXiv. https://doi.org/10.48550/arXiv.1802.03426',
    'Munn, P. (2008). Building research capacity collaboratively: Can we take ownership of our future? *British Educational Research Journal, 34*(4), 413–430. https://doi.org/10.1080/01411920802065664',
    'Murray, J., Campbell, A., Hextall, I., Hulme, M., Jones, M., Mahony, P., Menter, I., Procter, R., & Wall, K. (2009). Research and teacher education in the UK: Building capacity. *Teaching and Teacher Education, 25*(7), 944–950. https://doi.org/10.1016/j.tate.2009.01.011',
    'Oancea, A., Fancourt, N., Robson, J., Thompson, I., Childs, A., & Nuseibeh, N. (2021). Research capacity-building in teacher education. *Oxford Review of Education, 47*(1), 98–119. https://doi.org/10.1080/03054985.2020.1842184',
    'Page, M. J., McKenzie, J. E., Bossuyt, P. M., Boutron, I., Hoffmann, T. C., Mulrow, C. D., Shamseer, L., Tetzlaff, J. M., Akl, E. A., Brennan, S. E., Chou, R., Glanville, J., Grimshaw, J. M., Hróbjartsson, A., Lalu, M. M., Li, T., Loder, E. W., Mayo-Wilson, E., McDonald, S., … Moher, D. (2021). The PRISMA 2020 statement: An updated guideline for reporting systematic reviews. *BMJ, 372*, n71. https://doi.org/10.1136/bmj.n71',
    'Pinninti, L. R. (2025). Developing English language teachers’ action research competencies through an exploratory action research project. *Profile: Issues in Teachers’ Professional Development, 27*(1), 13–29. https://doi.org/10.15446/profile.v27n1.113465',
    'Prabandari, C. S., Badiozaman, I. F. A., & Turner, K. (2024). Exploring challenges of Indonesian EFL teachers in adopting teacher-researcher identity through classroom action research. *LLT Journal: Journal on Language and Language Teaching, 27*(1), 419–433. https://doi.org/10.24071/llt.v27i1.8529',
    'Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. In *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing (EMNLP-IJCNLP)* (pp. 3982–3992). Association for Computational Linguistics. https://doi.org/10.18653/v1/D19-1410',
    'Röder, M., Both, A., & Hinneburg, A. (2015). Exploring the space of topic coherence measures. In *Proceedings of the Eighth ACM International Conference on Web Search and Data Mining* (pp. 399–408). ACM. https://doi.org/10.1145/2684822.2685324',
    'Suyo-Vega, J. A., Meneses-La-Riva, M. E., Fernández-Bedoya, V. H., Ocupa-Cabrera, H. G., Alvarado-Suyo, S. A., da Costa Polonia, A., Miotto, A. I., & Gago-Chávez, J. D. J. S. (2022). University teachers’ self-perception of digital research competencies: A qualitative study conducted in Peru. *Frontiers in Education, 7*, Article 1004967. https://doi.org/10.3389/feduc.2022.1004967',
    'Tatto, M. T. (2021). Developing teachers’ research capacity: The essential role of teacher education. *Teaching Education, 32*(1), 27–46. https://doi.org/10.1080/10476210.2020.1860000',
    'van Eck, N. J., & Waltman, L. (2010). Software survey: VOSviewer, a computer program for bibliometric mapping. *Scientometrics, 84*(2), 523–538. https://doi.org/10.1007/s11192-009-0146-3',
    'Victoria-Maldonado, J. J., Roque-Herrera, Y., Berral-Ortiz, B., & Sarmiento Benavides, A. S. (2024). Comparison of digital research skills between Spain and Ecuador. *Journal of E-Learning and Knowledge Society, 20*(3), 90–100. https://doi.org/10.20368/1971-8829/1136031',
    'White, S., Down, B., Mills, M., Shore, S., & Woods, A. (2021). Strengthening a research-rich teaching profession: An Australian study. *Teaching Education, 32*(3), 338–352. https://doi.org/10.1080/10476210.2020.1737666',
    'Willemse, T. M., Boei, F., & Pillen, M. (2016). Fostering teacher educators’ professional development on practice-based research through communities of inquiry. *Vocations and Learning, 9*(1), 85–110. https://doi.org/10.1007/s12186-015-9142-3',
]
for ref in refs:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.5)
    runs(p, ref)

doc.save(OUT + 'manuscript_research-skills_bibliometric_BERTopic.docx')
print('saved')
