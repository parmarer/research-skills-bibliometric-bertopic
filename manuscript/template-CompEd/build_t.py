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


# ===================== Manuscript 3: five topics, reported in the structure of Chen et al. (2020) =====================
F = '/mnt/project-files/manuscript/template-CompEd/figures/'

def fig(path, num, title, width=6.3):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(10); c.paragraph_format.line_spacing = 1.0
    r = c.add_run(f'Fig. {num}. '); r.bold = True; r.font.size = Pt(10)
    runs(c, title, size=10)

def tcap(num, title):
    p = doc.add_paragraph(); p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = 1.0
    r = p.add_run(f'Table {num}'); r.bold = True; r.font.size = Pt(10)
    p2 = doc.add_paragraph(); p2.paragraph_format.keep_with_next = True; p2.paragraph_format.line_spacing = 1.0
    p2.paragraph_format.space_after = Pt(4)
    runs(p2, title, size=10)

# ---------------- title page
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('Topics and Trends in Research Skills Development among Teachers and Academic Staff over Two Decades: A Bibliometric and BERTopic Analysis')
r.bold = True; r.font.size = Pt(15)
para('Panuwat Khemklad', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
para('[[Affiliation, ORCID and corresponding-author e-mail to be added]]', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
para('*Manuscript draft 3, 10 December 2026. Structure and reporting style follow Chen, Zou, Cheng and Xie (2020). Topic labels are provisional until the author completes the second-reader review. Text highlighted in yellow marks items for the author to confirm.*', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, size=10)

para('**Keywords:** research skills; research competence; teachers; academic staff; BERTopic; topic modelling; bibliometric analysis', indent=False)

# ---------------- 1 Introduction (brief)
H('1. Introduction')
para('Teachers and academic staff are increasingly expected to engage in research, whether by inquiring into their own teaching, by using evidence in professional decisions, or, in universities, by producing publishable research. Studies have examined this expectation from several angles, including national programmes for research capacity building in teacher education (Murray et al., 2009; Oancea et al., 2021), the role of teacher education in developing teachers’ research capacity (Tatto, 2021), strategies for building the research capacity of university faculty (Huenneke et al., 2017) and the digital research skills of university teachers (Guillén-Gámez et al., 2020). Because these studies are published across several fields, it is difficult to see which countries and institutions produce them, how they collaborate, and which topics have gained or lost attention.')
para('Topic modelling is a natural language processing approach that uncovers latent topics in large collections of text, and its combination with bibliometric indicators has been used to profile research fields and their contributors (Chen et al., 2020). BERTopic (Grootendorst, 2022) clusters documents on the basis of contextual sentence embeddings and is therefore suited to short texts such as abstracts. Following the topic-based bibliometric approach of Chen et al. (2020), the present study analysed 180 journal articles on the research skills development of teachers and academic staff published between 2007 and 2026. It addressed five research questions:')
for t in ['(1) Which countries/regions and institutions were the major contributors to research on the research skills development of teachers and academic staff?',
          '(2) What were the scientific collaborations among the major contributors like?',
          '(3) In which research skills development topics was the Scopus research community interested?',
          '(4) How did these research topics evolve over time?',
          '(5) Which research skills development topics are emerging or rising, and what do they suggest for future research?']:
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(0.4); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; runs(p, t)

# ---------------- 2 Dataset and method
H('2. Dataset and method')
para('The dataset acquisition and analysis procedure is depicted in Fig. 1. It comprised three sub-processes: (i) data retrieval and screening, (ii) performance and collaboration analysis, and (iii) topic modelling and the analysis of its results. These sub-processes are described in the following sub-sections.')
fig(F + 'Fig1_flowchart.png', 1, 'Flowchart of the dataset acquisition and analysis methodology.', width=6.5)

H('2.1. Data retrieval, screening and preprocessing', 2)
para('Articles were retrieved from Scopus with the following search string, which combined population, intervention and outcome terms and limited the results to English-language journal articles in the Social Sciences and Psychology published after 2006: TITLE-ABS-KEY ((improv* OR develop* OR enhanc* OR program* OR train* OR empower* OR build*) AND ("research skill*" OR "research competenc*" OR "research capacit*") AND (teacher* OR lecturer* OR instructor* OR "academic staff*" OR "faculty member*" OR "university teacher*")). The final export, retrieved on [[1 December 2026]], contained 796 records. Citation counts were those recorded in Scopus on that date.')
para('The records were screened on title and abstract against nine eligibility criteria (Table 1). One duplicate and one record without an abstract were removed, and 614 records were excluded because the population (339), the outcome (159) or both (116) were not eligible. Screening was assisted by a large language model and verified by the author; 90 records first rated uncertain were resolved on the title and abstract (38 included, 52 excluded). The final corpus contained 180 articles. In the analysis of countries, affiliations in England, Scotland, Wales and Northern Ireland were unified as the United Kingdom, and institution names were harmonised with a manual dictionary (390 affiliation strings mapped to 287 institutions).')
tcap(1, 'Eligibility criteria.')
table(['Criterion', 'Inclusion', 'Exclusion'], [
    ['Population', 'In-service teachers (including teacher educators) and academic staff (lecturers, professors, instructors, tutors)', 'Pre-service teachers; students'],
    ['Intervention/exposure', 'Any', '–'],
    ['Outcome', 'Research skills, competence, literacy, capability, proficiency, expertise or capacity', 'Other outcomes'],
    ['Research design', 'Any', '–'],
    ['Publication type; period', 'Journal article; 2006 to the present', 'Other types'],
    ['Subject area; language', 'Social Sciences or Psychology; English', 'Other areas or languages'],
    ['Data completeness', 'Title and abstract available', 'No abstract'],
], widths=[1.6, 3.2, 1.7], size=9.5)
para('The input to topic modelling was the title, abstract and author keywords of each article (median 215 words), with copyright and publisher statements removed. Embeddings were computed on the unaltered text. For topic description, the text was lowercased, multiword terms (for example, *action research* and *teacher education*) were joined, and stop words, including the search terms and academic boilerplate, were removed; unigrams and bigrams occurring in at least two documents and in no more than 90% of documents formed the vocabulary.')

H('2.2. BERTopic modelling', 2)
para('BERTopic (Grootendorst, 2022; version 0.17.4) embeds each document with a sentence-transformer model, reduces the dimensionality of the embeddings, clusters them and describes each cluster by its distinguishing words. Documents were embedded with all-mpnet-base-v2 (Reimers & Gurevych, 2019), reduced to five dimensions with UMAP (McInnes et al., 2018), clustered with HDBSCAN (Campello et al., 2013) and described with class-based TF-IDF (c-TF-IDF). Because each document is assigned to one topic, topic proportions are the shares of documents assigned to each topic.')
para('The number of topics follows from the clustering parameters. Thirty-six configurations were compared on NPMI and C_V coherence (Röder et al., 2015), topic diversity and the share of outliers, and the five best were refitted with ten random seeds. The configuration with the highest mean adjusted Rand index across seeds (15 neighbours, minimum cluster size 6, minimum samples 2) produced ten topics, and its 22 outlier documents (12.2%) were reassigned to the nearest topic.')
para('Only five of the ten topics were recovered (Jaccard overlap ≥ 0.5) in at least eight of ten new seed runs; the others were unstable, and three of them concerned closely related aspects of research in teacher education. The final model therefore retained the five stable topics and reassigned the remaining documents to the retained topic with the most similar centroid (Table 2). The five-topic solution had an NPMI of −0.078, a C_V of 0.407 and a topic diversity of 0.98, and all five topics were recovered in at least nine of ten new seed runs.')
tcap(2, 'Comparison of the ten-topic and five-topic solutions.')
table(['Five-topic solution (final)', 'Topics of the ten-topic solution absorbed (documents)', 'n'], [
    ['K1 Faculty research capacity and publishing', 'T1 Faculty mentoring and capacity building (31); T9 International publishing capacity (6); T10 Non-traditional higher education research profiles (6); T3, T8 (1 each)', '45'],
    ['K2 Teachers’ action research and engagement', 'T2 Action research competence (22); T3 Language teachers’ research engagement (7); T8 (1)', '30'],
    ['K3 Measuring research competence', 'T4 Measuring research competence (22); T3 (4); T9, T10 (1 each)', '28'],
    ['K4 Teacher education research capacity', 'T5 Practitioner research and supervision (20); T8 Research-rich teaching profession (16); T7 System-level capacity building (12); T3 (12)', '60'],
    ['K5 Digital research competence', 'T6 Digital research competence (15); T3, T7 (1 each)', '17'],
], widths=[2.0, 3.9, 0.5], size=9.5)

H('2.3. Analysis of the topic modelling results', 2)
para('Each topic was labelled in three steps: (1) interpretation of its most discriminating c-TF-IDF terms, with KeyBERT-inspired terms as a check; (2) reading of the five documents closest to the topic centroid; and (3) review by a second reader. Draft labels were produced by a large language model and reviewed by the author. For example, the terms of K3 included *research competence*, *factor*, *competency* and *validity*, and its most representative articles examined teachers’ research competence as a factor in educational quality (Hetmanenko & Khoruzha, 2026), assessed Filipino teachers’ research competence (Abella et al., 2024) and validated a questionnaire on teachers’ scientific-research skills (Chura-Quispe et al., 2024); the topic was therefore labelled *measuring research competence*. [[The labels are provisional until the author completes the second-reader review.]]')
para('Topic proportions were calculated for the whole corpus and for each year. Monotonic trends in annual proportions from 2007 to 2026 were tested with the Mann–Kendall test (Mann, 1945); the one article in press dated 2027 was coded as 2026. As a complementary check, a Poisson regression of each topic’s annual count, with total annual output as an offset, gave the incidence rate ratio (IRR) per decade. Topic similarity was measured by the cosine similarity between topic centroids, and topic distributions were computed for the most productive countries, institutions and years.')
para('Contributors were evaluated by article count (TP), citation count (TC) and Hirsch index (H; Hirsch, 2005) under full counting. Collaboration was analysed with co-authorship networks of countries and institutions (van Eck & Waltman, 2010) and with the shares of single-authored, domestic and international articles.')

# ---------------- 3 Results
H('3. Results')
H('3.1. Analyses of the trends of the article and citation counts', 2)
para('Annual output was low from 2007 to 2019 (one to eight articles a year) and then rose to 17 articles in 2022 and a peak of 28 in 2024 (Fig. 2); 101 articles (56.1%) appeared in 2022–2026, an annual growth rate of 17.4%. The 180 articles appeared in 118 journals, were written by 478 authors and received 1,920 citations (mean 10.67; corpus h-index 23). Citations peaked for articles published in 2009 and 2024, and the low counts for 2025–2026 reflect their short citation window.')
fig(F + 'Fig2_annual_articles_citations.png', 2, 'Year-by-year analyses of the article and citation counts.', width=5.8)

H('3.2. Prolific countries/regions and institutions', 2)
para('Fifty-seven countries contributed to the corpus, and the 12 countries in Table 3, each with at least six articles, contributed to 80% of it. The United Kingdom, Australia and the United States had the highest Hirsch indices. The Netherlands matched the Philippines’ Hirsch index with fewer than half as many articles, whereas Asian countries whose output began after 2015, such as China, Kazakhstan, Malaysia and Thailand, ranked high in output but lower in citations.')
tcap(3, 'Top countries ranked by the article count.')
table(['Country', 'TP', 'TC (R)', 'H (R)'], [
    ['United Kingdom', '27', '430 (1)', '13 (1)'], ['United States', '19', '350 (2)', '7 (3)'], ['Australia', '16', '321 (3)', '10 (2)'],
    ['Philippines', '16', '84 (6)', '5 (4)'], ['China', '9', '42 (11)', '3 (11)'], ['Kazakhstan', '9', '39 (13)', '4 (6)'],
    ['Malaysia', '8', '47 (10)', '4 (6)'], ['Netherlands', '7', '111 (5)', '5 (4)'], ['Spain', '6', '78 (7)', '4 (6)'],
    ['Norway', '6', '70 (8)', '4 (6)'], ['Thailand', '6', '40 (12)', '2 (16)'], ['Indonesia', '6', '30 (18)', '4 (6)'],
], widths=[2.2, 0.8, 1.2, 1.2])
note('TP: article count; TC: citation count; H: Hirsch index within the corpus; R: rank among the 57 contributing countries.')
para('Table 4 lists the 17 institutions with at least three articles. Together they contributed to only 33 articles (18.3%), so output was dispersed among 287 institutions. Six of the 17 were British and four Kazakh; the University of East London led (six articles), followed by Liverpool John Moores University and University College London (five each). The Kazakh institutions had similar output but low citation counts because their articles appeared from 2022 onwards.')
tcap(4, 'Top institutions ranked by the article count.')
table(['Institution', 'Country', 'TP', 'TC (R)', 'H (R)'], [
    ['University of East London', 'United Kingdom', '6', '115 (4)', '5 (1)'],
    ['Liverpool John Moores University', 'United Kingdom', '5', '103 (6)', '5 (1)'],
    ['University College London', 'United Kingdom', '5', '103 (6)', '4 (3)'],
    ['University of Glasgow', 'United Kingdom', '4', '112 (5)', '4 (3)'],
    ['K. Zhubanov Aktobe Regional University', 'Kazakhstan', '4', '18 (75)', '4 (3)'],
    ['University of Málaga', 'Spain', '3', '72 (10)', '3 (6)'],
    ['Amsterdam University of Applied Sciences', 'Netherlands', '3', '45 (17)', '3 (6)'],
    ['Queensland University of Technology', 'Australia', '3', '43 (19)', '3 (6)'],
    ['University of Manchester', 'United Kingdom', '3', '39 (22)', '3 (6)'],
    ['University of Cambridge', 'United Kingdom', '3', '38 (23)', '2 (15)'],
    ['University of Melbourne', 'Australia', '3', '33 (29)', '3 (6)'],
    ['Sultan Idris Education University', 'Malaysia', '3', '32 (37)', '3 (6)'],
    ['University of the Philippines', 'Philippines', '3', '20 (69)', '3 (6)'],
    ['Abai Kazakh National Pedagogical University', 'Kazakhstan', '3', '17 (82)', '1 (34)'],
    ['Oslo Metropolitan University', 'Norway', '3', '16 (86)', '2 (15)'],
    ['Baishev University', 'Kazakhstan', '3', '14 (94)', '3 (6)'],
    ['Kh. Dosmukhamedov Atyrau University', 'Kazakhstan', '3', '12 (103)', '3 (6)'],
], widths=[2.8, 1.3, 0.5, 1.0, 0.9], size=9.5)
note('TP: article count; TC: citation count; H: Hirsch index within the corpus; R: rank among the 287 contributing institutions.')

H('3.3. Analysis of the scientific collaborations', 2)
para('Articles had a mean of 2.94 authors. Single authorship fell from 40.0% in 2007–2011 to 10.9% in 2022–2026, while international co-authorship rose from none to 25.7%. The network of the 20 most productive countries (Fig. 3) had 18 links, and seven of these countries had no co-authored article with the others. Malaysia had the most partners (six), followed by the United States (five), and no pair of countries co-authored more than two articles.')
fig(F + 'Fig4_top20_country_collab.png', 3, 'Collaborations among the 20 most productive countries.')
para('The network of the 17 most productive institutions (Fig. 4) had 17 links, most of them within the United Kingdom, where the University of East London and Liverpool John Moores University had the strongest tie (five articles). A separate group linked three Kazakh regional universities, and only two links crossed national borders. Seven institutions had no link within the group.')
fig(F + 'Fig5_top_institution_collab.png', 4, 'Collaborations among the 17 most productive institutions.')

H('3.4. Topic identification, trends, and correlations', 2)
para('Table 5 shows the five topics with their representative terms, proportions, labels and trends. The KeyBERT-inspired representations gave consistent interpretations for every topic. Teacher education research capacity (33.3%) and faculty research capacity and publishing (25.0%) were the largest topics, followed by teachers’ action research and engagement (16.7%), measuring research competence (15.6%) and digital research competence (9.4%).')
tcap(5, 'Discriminating terms, proportions in the whole corpus, topic labels and developmental trends.')
table(['Representative terms', '%', 'Label (provisional)', 'Trend', 'p'], [
    ['teacher education, teacher educator, practice, research literacy, teaching, research capacity, school, learning, professional, building', '33.3', 'K4 Teacher education research capacity', '–', '0.948'],
    ['faculty, academic, universities, staff, higher education, lecturers, mentorship, productivity, academic staff, medical', '25.0', 'K1 Faculty research capacity and publishing', '↓↓', '0.034'],
    ['action research, professional development, mentoring, program, science, action research skills, writing, EFL, schools, reflective', '16.7', 'K2 Teachers’ action research and engagement', '↑↑', '0.021'],
    ['research competence, competence, factor, educational, scientific, competency, validity, competencies, secondary, research skill', '15.6', 'K3 Measuring research competence', '↑↑↑', '0.002'],
    ['digital, technology, digital research skill, information, ICT, training, technologies, research skill, level, virtual', '9.4', 'K5 Digital research competence', '↑↑', '0.018'],
], widths=[3.0, 0.5, 1.8, 0.6, 0.6], size=9)
note('Topics are ranked by proportion in descending order. Trends are from the Mann–Kendall test on annual topic proportions, 2007–2026. ↑↑ (↓↓) and ↑↑↑: significantly increasing (decreasing) trend at p < .05 and p < .01; –: no trend.')
para('Three topics increased significantly (Fig. 5): teachers’ action research and engagement (Kendall’s τ = 0.36), measuring research competence (τ = 0.47) and digital research competence (τ = 0.33). Faculty research capacity and publishing decreased (τ = −0.35), and teacher education research capacity showed no trend (τ = 0.02). The Poisson IRRs per decade agreed in direction (K2 2.42, K3 2.77, K5 3.69, K1 0.52, K4 0.68), although the estimate for K5 was at the boundary of significance (*p* = .051).')
fig(F + 'Fig6_annual_topic_proportion.png', 5, 'Annual topic proportion within the whole corpus for the five topics (dashed lines: linear fit).')
para('Topic similarity is shown in Fig. 6. K4 and K2 were the most similar pair (0.91), followed by K4 and K3 (0.88), K3 and K5 (0.86) and K2 and K3 (0.85). K1 was the most distinct topic (0.83 or lower with every other topic).')
fig(F + 'Fig7_topic_similarity.png', 6, 'Similarity between the five topics.', width=5.2)

H('3.5. Topic distributions of the prolific countries/regions and institutions and the annual topic distributions', 2)
para('Fig. 7 shows the topic distributions of the most productive countries and institutions. The United Kingdom (63%), Norway (83%) and the Netherlands (71%) concentrated on teacher education research capacity, and the United States on faculty research capacity (53%). Malaysia was most active in measuring research competence (62%), Indonesia in action research (50%) and Spain in digital research competence (67%), whereas the Philippines, China and Kazakhstan spread their work across topics. The British institutions contributed mainly to teacher education research capacity.')
fig(F + 'Fig8_topics_by_contributor.png', 7, 'Topic proportion distributions of the prolific countries and institutions.', width=5.8)
para('Fig. 8 shows the topic distribution by year. Until about 2018, one or two topics, faculty research capacity and teacher education research capacity, dominated most years. Measuring research competence appeared from 2015 and digital research competence every year from 2020, and since 2019 every year has included at least four of the five topics.')
fig(F + 'Fig9_topics_by_year.png', 8, 'Topic proportion distributions by year.')

# ---------------- 4 Discussion
H('4. Discussion')
H('4.1. The most representative research work for each topic', 2)
para('The most cited article of each topic gives an entry point into it. For K1, Cook and Steinert (2013) reviewed online faculty development for health professions faculty. For K2, Yang et al. (2022) examined how university teachers of Chinese as a second language used personal networks to build research capacity. For K3, Kin et al. (2022) related Malaysian teachers’ perceived competencies, including research competency, to their attitudes toward change. For K4, Tatto (2021) reviewed research by, with and for teachers and the role of teacher educators. For K5, Guillén-Gámez et al. (2020) found an average level of ICT use for research among 867 Spanish university teachers.')
H('4.2. Interpretations of the topics with significantly increasing trends', 2)
para('Three topics increased significantly, which indicates where the field is moving (RQ5). *Measuring research competence* had the strongest trend (τ = 0.47, *p* = .002); its focus on the components of research competence and on instruments to assess it (Abella et al., 2024; Chura-Quispe et al., 2024) suggests a move from advocating research capacity towards specifying and measuring it, a precondition for evaluating interventions.')
para('*Teachers’ action research and engagement* (τ = 0.36, *p* = .021) shows that action research is a common route through which in-service teachers, often teachers of English as a foreign language, develop research skills (Pinninti, 2025; Prabandari et al., 2024), and that teacher-education universities are integrating it into their practice (Berikkhanova et al., 2023).')
para('*Digital research competence* is the smallest topic but the most recent (mean year 2022.9; τ = 0.33, *p* = .018), reflecting growing interest in university teachers’ use of digital tools for research (Suyo-Vega et al., 2022; Victoria-Maldonado et al., 2024). Because the topic is small and its Poisson estimate was borderline, it is best treated as an emerging topic to be monitored.')
H('4.3. Global changes of research topics/trends', 2)
para('*Faculty research capacity and publishing* fell from 40% of articles in 2007–2011 to 18% in 2022–2026, although it remained the most cited topic; its share declined because newer topics grew, not because the work stopped (Kuzembayeva et al., 2024). *Teacher education research capacity* showed no monotonic trend: it peaked in 2008–2009 with a coordinated British programme (Christie & Menter, 2009; Munn, 2008; Murray et al., 2009) and again in 2016–2021 (Oancea et al., 2021; White et al., 2021), and appears to be a mature area. The annual distributions confirm that the field has broadened since 2019 from institutional and system-level capacity building towards the research competence of individual teachers.')
H('4.4. Topic correlations', 2)
para('The three topics on individual competence (K2, K3 and K5) were closely linked to each other and to K4. The similarity of action research and teacher education reflects that action research is both professional development for teachers and a practice that teacher educators teach and model (Willemse et al., 2016), and the link between measurement and digital competence suggests that digital skills are increasingly treated as part of research competence. The distinctness of K1 suggests that research on university faculty and research on teachers have developed largely in parallel.')
H('4.5. Scientific collaboration and topic distributions of the main contributors', 2)
para('Countries specialised in different topics. The closely collaborating British institutions shared a focus on teacher education research capacity, reflecting their joint national programme (Murray et al., 2009). The highly cited Anglophone countries concentrated on the two institutional capacity topics, whereas newer Asian contributors were more active in the rising topics. Because these groups seldom co-authored (Fig. 3), they have had few opportunities to share instruments and intervention designs.')
H('4.6. Implications for future directions concerning research skills development', 2)
para('For professional development, the rise of action research suggests that practice-based inquiry combined with mentoring and writing support is a promising route for developing teachers’ research skills. For assessment and evaluation, the growth of the measurement topic provides instruments to diagnose needs and evaluate programmes, provided that they are validated for the population and context. Programmes should also address the digital dimension of research work, and the British experience suggests that coordinated national initiatives can build a durable body of work, an option for countries now expanding this research, including Thailand.')
para('Future research should (1) validate research competence instruments across cultures and test measurement invariance; (2) evaluate action research, mentoring and digital training programmes longitudinally or experimentally with validated measures; (3) develop frameworks for digital research competence, including the responsible use of artificial intelligence tools; (4) bridge research on university faculty and on school teachers; and (5) build international partnerships between established Anglophone and growing Asian contributors.')

# ---------------- 5 Conclusion
H('5. Conclusion')
para('This study combined bibliometric analysis and BERTopic to map research on the research skills development of teachers and academic staff. The field originated in a few Anglophone countries and is expanding in Asia, collaborates mainly within national boundaries, and has shifted from building research capacity in institutions and systems towards the action research, measured competence and digital research competence of individual teachers. These findings can help researchers position their work, help teacher educators prioritise content, and help policy-makers identify promising areas and partners.')
para('The study has limitations. The corpus was limited to English-language Scopus journal articles and was screened on titles and abstracts with language-model assistance verified by one author. The corpus is small, particularly for 2007–2011, so trend tests have limited power, and 2026 was incomplete at retrieval. BERTopic assigns each document to one topic, and topic boundaries depended on the embedding model; mixed-membership models such as structural topic models could be used in future work. Finally, the topic labels are provisional, and citation counts were not normalised for publication age.')

H('Declaration of generative AI use')
para('A large language model (Claude, Anthropic) assisted with title-and-abstract screening, the drafting of topic labels and the drafting of this manuscript. The author verified all screening decisions, [[reviewed the topic labels]] and takes full responsibility for the content.', indent=False)
H('Data availability')
para('The screening workbook, analysis notebooks, tables, figures and network files are available from the author [[or in a public repository to be specified]].', indent=False)

H('References')
refs = [
    'Abella, J. Y., Cadorna, E. A., Taban, J. G., & Ramirez, L. V. (2024). An assessment of Filipino public school teachers’ research competence: A basis for an enhancement professional development programme. *International Journal of Learning, Teaching and Educational Research, 23*(12), 258–278. https://doi.org/10.26803/ijlter.23.12.14',
    'Berikkhanova, A., Sapargaliyeva, B., Ibraimova, Z., Sarsenbayeva, L., Assilbayeva, F., Baidildinova, D., & Wilson, E. (2023). Conceptualising the integration of action research into the practice of teacher education universities in Kazakhstan. *Education Sciences, 13*(10), Article 1034. https://doi.org/10.3390/educsci13101034',
    'Campello, R. J. G. B., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. In J. Pei, V. S. Tseng, L. Cao, H. Motoda, & G. Xu (Eds.), *Advances in knowledge discovery and data mining: PAKDD 2013* (Lecture Notes in Computer Science, Vol. 7819, pp. 160–172). Springer. https://doi.org/10.1007/978-3-642-37456-2_14',
    'Chen, X., Zou, D., Cheng, G., & Xie, H. (2020). Detecting latent topics and trends in educational technologies over four decades using structural topic modeling: A retrospective of all volumes of *Computers & Education*. *Computers & Education, 151*, Article 103855. https://doi.org/10.1016/j.compedu.2020.103855',
    'Christie, D., & Menter, I. (2009). Research capacity building in teacher education: Scottish collaborative approaches. *Journal of Education for Teaching, 35*(4), 337–354. https://doi.org/10.1080/02607470903220414',
    'Chura-Quispe, G., Laura-De-la-Cruz, B. D., Caballero, P. R. M. N., Chura, E. C. S., & Orihuela, H. O. G. T. (2024). Design and validation of the scientific-research skills questionnaire for basic education teachers. *Qubahan Academic Journal, 4*(3), 347–363. https://doi.org/10.48161/qaj.v4n3a909',
    'Cook, D. A., & Steinert, Y. (2013). Online learning for faculty development: A review of the literature. *Medical Teacher, 35*(11), 930–937. https://doi.org/10.3109/0142159X.2013.827328',
    'Grootendorst, M. (2022). *BERTopic: Neural topic modeling with a class-based TF-IDF procedure* (arXiv:2203.05794). arXiv. https://doi.org/10.48550/arXiv.2203.05794',
    'Guillén-Gámez, F. D., Ruiz-Palmero, J., Sánchez-Rivas, E., & Colomo-Magaña, E. (2020). ICT resources for research: An ANOVA analysis on the digital research skills of higher education teachers comparing the areas of knowledge within each gender. *Education and Information Technologies, 25*(5), 4575–4589. https://doi.org/10.1007/s10639-020-10176-6',
    'Hetmanenko, L., & Khoruzha, L. (2026). Research competence of a modern teacher as a factor in improving the quality of education. *International Journal of Modern Education and Computer Science, 18*(5), 134–148. https://doi.org/10.5815/ijmecs.2026.05.08',
    'Hirsch, J. E. (2005). An index to quantify an individual’s scientific research output. *Proceedings of the National Academy of Sciences, 102*(46), 16569–16572. https://doi.org/10.1073/pnas.0507655102',
    'Huenneke, L. F., Stearns, D. M., Martinez, J. D., & Laurila, K. (2017). Key strategies for building research capacity of university faculty members. *Innovative Higher Education, 42*(5–6), 421–435. https://doi.org/10.1007/s10755-017-9394-y',
    'Kin, T. M., Omar, A. K., Musa, K., & Ghouri, A. M. (2022). Leading teaching and learning in the era of Education 4.0: The relationship between perceived teacher competencies and teacher attitudes toward change. *Asian Journal of University Education, 18*(1), 65–80. https://doi.org/10.24191/ajue.v18i1.17171',
    'Kuzembayeva, G., Idrissov, S., Tashmukhambetov, B., Jumagaliyeva, U., & Maydangalieva, Z. (2024). Capacity building of early career researchers through the mentoring program in Kazakhstan. *Journal of Social Studies Education Research, 15*(5), 266–296.',
    'Mann, H. B. (1945). Nonparametric tests against trend. *Econometrica, 13*(3), 245–259. https://doi.org/10.2307/1907187',
    'McInnes, L., Healy, J., & Melville, J. (2018). *UMAP: Uniform manifold approximation and projection for dimension reduction* (arXiv:1802.03426). arXiv. https://doi.org/10.48550/arXiv.1802.03426',
    'Munn, P. (2008). Building research capacity collaboratively: Can we take ownership of our future? *British Educational Research Journal, 34*(4), 413–430. https://doi.org/10.1080/01411920802065664',
    'Murray, J., Campbell, A., Hextall, I., Hulme, M., Jones, M., Mahony, P., Menter, I., Procter, R., & Wall, K. (2009). Research and teacher education in the UK: Building capacity. *Teaching and Teacher Education, 25*(7), 944–950. https://doi.org/10.1016/j.tate.2009.01.011',
    'Oancea, A., Fancourt, N., Robson, J., Thompson, I., Childs, A., & Nuseibeh, N. (2021). Research capacity-building in teacher education. *Oxford Review of Education, 47*(1), 98–119. https://doi.org/10.1080/03054985.2020.1842184',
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
    'Yang, W., Li, C., & Gao, X. (2022). Relational agency of university teachers of Chinese as a second language: A personal network perspective. *Frontiers in Psychology, 12*, Article 790592. https://doi.org/10.3389/fpsyg.2021.790592',
]
for ref in refs:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)
    runs(p, ref)

import os
os.makedirs(OUT + 'template-CompEd', exist_ok=True)
doc.save(OUT + 'template-CompEd/manuscript_research-skills_BERTopic5_CompEd-style.docx')
print('saved')
