import re
s = open('build.py').read()

def block(start, end, new):
    global s
    i = s.index(start); j = s.index(end, i)
    s = s[:i] + new + s[j:]

def line(prefix, new):
    global s
    i = s.index(prefix); j = s.index('\n', i)
    s = s[:i] + new + s[j:]

def rep(a, b):
    global s
    if a not in s:
        a = a.replace('\\u2019', '\u2019')
    assert a in s, a[:60]
    s = s.replace(a, b)

rep("OUT = '/mnt/project-files/manuscript/'", "OUT = '/mnt/project-files/manuscript/'\nK10 = '/mnt/project-files/topic-modeling/bertopic/k10_initial/figures/'\nFK = '/mnt/project-files/manuscript/k10/figures/'")
K10 = "/mnt/project-files/topic-modeling/bertopic/k10_initial/figures/"
FK = "/mnt/project-files/manuscript/k10/figures/"

# ---- output path
rep("doc.save(OUT + 'manuscript_research-skills_bibliometric_BERTopic.docx')",
    "doc.save(OUT + 'k10/manuscript_research-skills_bibliometric_BERTopic_10topics.docx')")

# ---- title
rep("r = p.add_run('Topics and Trends in Research Skills Development among Teachers and Academic Staff over Two Decades: A Bibliometric and BERTopic Analysis')",
    "r = p.add_run('Ten Research Topics in Two Decades of Research Skills Development among Teachers and Academic Staff: Evidence from Bibliometric Analysis and BERTopic Modelling')")

# ---- abstract
line("para('Research skills enable teachers and academic staff",
"para('Research skills enable teachers and academic staff to inquire into their own practice, use evidence and contribute to knowledge, yet studies of how these skills are developed are scattered across school education, teacher education and higher education. This study mapped two decades of this literature by combining bibliometric analysis with BERTopic topic modelling at a fine-grained level of ten topics. A Scopus search identified 796 records; after title-and-abstract screening against nine eligibility criteria, 180 journal articles published between 2007 and 2026 were analysed. Performance analysis and co-authorship networks addressed the contributing countries, institutions and collaborations (RQ1–RQ2). BERTopic, using sentence embeddings, UMAP, HDBSCAN and class-based TF-IDF, identified the research topics, their evolution and the emerging topics (RQ3–RQ5). Output grew by 17.4% a year, and 56% of the articles appeared in 2022–2026. The United Kingdom, the United States and Australia led in volume and citation impact, whereas the Philippines, Kazakhstan, China, Malaysia, Indonesia and Thailand produced most of the recent output. Collaboration was mainly domestic, and the country network remained sparse, with the United States as its main hub. Ten topics were identified, the largest being faculty mentoring and capacity building (17.2%), language teachers’ research engagement (13.9%), action research competence (12.2%) and the measurement of research competence (12.2%). System-level capacity building in teacher education dominated 2007–2011 (40% of articles) but almost disappeared by 2022–2026 (1%), whereas digital research competence and the measurement of research competence grew significantly faster than the field. Five topics were recovered in at least eight of ten model runs; the separation of the remaining fine-grained topics should be interpreted with caution. The findings indicate priorities for professional development, instrument validation and cross-national collaboration.', indent=False)")

# ---- method 2.6.3
block("H('2.6.3 Selecting the number of topics', 3)", "H('2.6.4 Temporal analysis', 3)",
"""H('2.6.3 The ten-topic solution', 3)
para('The selected configuration produced ten topics. This article reports the full ten-topic solution, which distinguishes sub-themes that merge in coarser solutions (for example, system-level capacity building and the research-rich teaching profession within teacher education, and language teachers’ research engagement within school teachers’ research). Its quality indices were NPMI = −0.091, C_V = 0.416 and topic diversity = 0.94. Negative NPMI values are common for short-text corpora, and coherence was used only to compare configurations. Because some fine-grained topics were less stable than others (Section 3.7), the stability of each topic is reported alongside its substantive results.')
""")

rep("Stability was assessed by refitting the final configuration with ten new seeds and with two alternative embedding models (BGE-base and SPECTER2). As a robustness check, the topics were compared with those of a latent Dirichlet allocation (LDA) model with four topics fitted to the same corpus.')",
    "Stability was assessed by refitting the final configuration with ten new seeds and with two alternative embedding models (BGE-base and SPECTER2); a topic was considered recovered in a run when its document set overlapped a topic of that run with a Jaccard coefficient of at least 0.5. As a robustness check, the topics were compared with those of a latent Dirichlet allocation (LDA) model with four topics fitted to the same corpus.')")

# ---- results 3.4 - 3.7
block("H('3.4 RQ3: Research topics', 2)", "# ------------------------------------------------------------------ 4 discussion",
"""H('3.4 RQ3: Research topics', 2)
para('BERTopic identified ten topics (Table 6, Figure 7). They fall into three groups: research capacity of academic staff in higher education (T1, T9, T10); research capacity in teacher education (T5, T7, T8); and the research competence and engagement of individual teachers (T2, T3, T4, T6).')
caption('Table 6', 'Topics identified by BERTopic (labels provisional)')
table(['Topic', 'n (%)', 'Top c-TF-IDF terms', 'Mean year', 'Mean citations', 'Stability (runs of 10)', 'Example studies'], [
    ['T1 Mentoring and institutional capacity building for faculty research productivity', '31 (17.2)', 'faculty, medical, mentorship, funding, nursing, mentees, productivity', '2017.5', '20.1', '10', 'Hemmings (2012); Huenneke et al. (2017); Kuzembayeva et al. (2024)'],
    ['T3 Research engagement, literacy and scholarly writing of language teachers', '25 (13.9)', 'language, writing, Chinese, agency, rural, English, academic writing', '2022.1', '6.7', '7', 'Bai et al. (2014); Tarrayo et al. (2021); Ulla (2018)'],
    ['T2 Action research competence of school and language teachers', '22 (12.2)', 'action research, action research skills, mentoring, program, science, schools', '2022.2', '4.8', '10', 'Berikkhanova et al. (2023); Pinninti (2025)'],
    ['T4 Conceptualising and measuring teachers\\u2019 research competence', '22 (12.2)', 'research competence, factor, competency, scientific, validity, reliability', '2022.9', '4.9', '9', 'Abella et al. (2024); Chura-Quispe et al. (2024)'],
    ['T5 Teacher educators as practitioner researchers and research supervisors', '20 (11.1)', 'student, modelling, teacher educator, practitioner, research literacy, inquiry', '2021.2', '9.2', '9', 'Willemse et al. (2016); Geerdink et al. (2016); Tatto (2021)'],
    ['T8 Towards a research-rich teaching profession', '18 (10.0)', 'teacher educator, profession, practice, teaching profession, inclusive, informed', '2018.2', '9.8', '4', 'Tanner & Davies (2009); White et al. (2021)'],
    ['T6 Digital research competence of university teachers', '15 (8.3)', 'digital, digital research skill, information, technology, ICT, training', '2023.3', '7.5', '10', 'Guillén-Gámez et al. (2020); Suyo-Vega et al. (2022)'],
    ['T7 System-level research capacity building in teacher education', '13 (7.2)', 'teacher education, research capacity building, policy, capacity building, network', '2012.2', '18.9', '4', 'Murray et al. (2009); Christie & Menter (2009); Oancea et al. (2021)'],
    ['T9 International publishing capacity of academic staff', '7 (3.9)', 'publication, international, journals, workshop, academic staff, reputable', '2021.7', '16.0', '5', 'Jackson (2009); Tran et al. (2020)'],
    ['T10 Research profiles of lecturers in non-traditional higher education', '7 (3.9)', 'lecturers, non-traditional, staff competence, models, profiles', '2018.0', '12.1', '7', 'Griffioen (2020); Baumann (2022)'],
], widths=[1.75, 0.6, 1.5, 0.5, 0.6, 0.6, 1.25], size=8.5)
note('Topics are ordered by size. Labels were drafted by a large language model and are subject to the author\\u2019s review. Stability = number of ten new seed runs in which the topic was recovered (Jaccard overlap of at least 0.5). Example studies are among the documents closest to the topic centroid or the most cited documents of the topic.')
figure(K10 + 'F1_topic_prevalence.png', 'Figure 7', 'Prevalence of the ten topics', width=5.6)
para('**Research capacity of academic staff.** The largest topic, **T1** (31 articles), concerns mentoring, funding and institutional programmes that build the research capacity and productivity of faculty members, including medical and nursing faculty (Hemmings, 2012; Huenneke et al., 2017; Kuzembayeva et al., 2024). It was the most cited topic (mean 20.1 citations) and contains the most cited article of the corpus (Cook & Steinert, 2013). **T9** (7 articles) addresses the capacity of academic staff to publish in international journals, often in non-English-speaking contexts, through workshops and writing retreats (Jackson, 2009; Tran et al., 2020). **T10** (7 articles), entirely European, examines the research profiles and competence of lecturers in universities of applied sciences and other non-traditional higher education institutions (Baumann, 2022; Griffioen, 2020).')
para('**Research capacity in teacher education.** **T7** (13 articles) concerns national and system-level programmes for building research capacity in teacher education, notably in the United Kingdom (Christie & Menter, 2009; Munn, 2008; Murray et al., 2009; Oancea et al., 2021). **T8** (18 articles) concerns teacher educators’ engagement with research and the aim of a research-rich teaching profession (Tanner & Davies, 2009; White et al., 2021). **T5** (20 articles) concerns teacher educators as practitioner researchers and as supervisors of student research (Geerdink et al., 2016; Tatto, 2021; Willemse et al., 2016).')
para('**Research competence and engagement of teachers.** **T3** (25 articles) concerns the research engagement, research literacy and scholarly writing of language teachers, many of them in China and the Philippines (Bai et al., 2014; Tarrayo et al., 2021; Ulla, 2018). **T2** (22 articles) concerns teachers’ action research competence and its development through professional development programmes (Berikkhanova et al., 2023; Pinninti, 2025; Prabandari et al., 2024). **T4** (22 articles) concerns the components of teachers’ research competence and the development and validation of instruments to assess it (Abella et al., 2024; Chura-Quispe et al., 2024). **T6** (15 articles) concerns university teachers’ digital research competence (Guillén-Gámez et al., 2020; Suyo-Vega et al., 2022; Victoria-Maldonado et al., 2024).')
para('The topics differed in setting and origin (Figure 8). T1, T6, T9 and T10 were almost entirely higher-education topics, whereas T2 and T4 were the main school-teacher topics (9 of 22 and 11 of 22 articles, respectively). European first authors (n = 58) concentrated on the teacher-education topics T8 (11 articles), T7 (10) and T5 (9), and on T10 (7, all European). East and Southeast Asian first authors (n = 43) concentrated on T3 (14), T2 (9) and T4 (9). First authors from North America (n = 16), Sub-Saharan Africa (n = 8) and Oceania (n = 14) concentrated on T1 (10, 6 and 5 articles, respectively). International co-authorship was most common in T6 (6 of 15 articles), T3 (7 of 25) and T2 (6 of 22), whereas T1 was mainly domestic (22 of 31).')
figure(K10 + 'F4_topics_by_region.png', 'Figure 8', 'Topics by region of the first author (percentage of the region\\u2019s articles)', width=6.3)

H('3.5 RQ4: Evolution of the topics', 2)
para('The topic structure changed markedly over the two decades (Table 7, Figure 9). In 2007–2011 the field was dominated by system-level capacity building in teacher education (T7, 40.0%) and faculty mentoring and capacity building (T1, 30.0%); together with the research-rich teaching profession (T8, 15.0%), these three topics accounted for 85% of the articles. T7 fell to 7.4% in 2012–2016 and to 1.0% in 2022–2026, and T1 declined steadily to 10.9%. Practitioner research and supervision (T5) rose to a peak in 2017–2021 (21.9%) and then declined. In 2022–2026 the largest topics were language teachers’ research engagement (T3, 17.8%), action research competence (T2, 16.8%) and the measurement of research competence (T4, 16.8%), followed by digital research competence (T6, 12.9%), which was absent before 2017. Because 2007–2011 includes only 20 articles, its shares are less precise than those of later periods.')
caption('Table 7', 'Share of each topic within each period (%)')
table(['Topic', '2007–2011 (n = 20)', '2012–2016 (n = 27)', '2017–2021 (n = 32)', '2022–2026 (n = 101)'], [
    ['T1 Faculty mentoring and capacity building', '30.0', '29.6', '18.8', '10.9'],
    ['T2 Action research competence', '5.0', '7.4', '6.2', '16.8'],
    ['T3 Language teachers\\u2019 research engagement', '0.0', '18.5', '6.2', '17.8'],
    ['T4 Measuring research competence', '0.0', '3.7', '12.5', '16.8'],
    ['T5 Practitioner research and supervision', '0.0', '11.1', '21.9', '9.9'],
    ['T6 Digital research competence', '0.0', '0.0', '6.2', '12.9'],
    ['T7 System-level capacity building', '40.0', '7.4', '6.2', '1.0'],
    ['T8 Research-rich teaching profession', '15.0', '14.8', '15.6', '5.9'],
    ['T9 International publishing capacity', '5.0', '0.0', '3.1', '5.0'],
    ['T10 Non-traditional HE research profiles', '5.0', '7.4', '3.1', '3.0'],
], widths=[2.5, 1.0, 1.0, 1.0, 1.0])
figure(FK + 'Fig_k10_share_by_period.png', 'Figure 9', 'Share of each topic by period')
para('This sequence describes a movement from capacity building in systems and institutions (T7, T1), through the practice of teacher educators as researchers and supervisors (T5, T8), to the competence of individual teachers: how it is developed through action research (T2) and research engagement (T3), how it is measured (T4) and how it extends into the digital domain (T6).')

H('3.6 RQ5: Emerging and rising topics', 2)
para('Table 8 and Figure 10 summarise the growth of each topic. Two topics grew significantly faster than the field as a whole: digital research competence (T6; IRR per decade 5.46, *p* = .038), which also had the most recent mean publication year (2023.3), and the measurement of research competence (T4; IRR 3.77, *p* = .025). Action research competence (T2; IRR 2.41, *p* = .083) and language teachers’ research engagement (T3; IRR 2.27, *p* = .079) increased their share by 10.5 and 9.0 percentage points, but their growth was not significant at the .05 level. International publishing capacity (T9) increased slightly but is small and uncertain. Two topics declined significantly in relative terms: system-level capacity building (T7; IRR 0.09, *p* < .001) and faculty mentoring and capacity building (T1; IRR 0.46, *p* = .009), although T1 remained the largest and most cited topic.')
caption('Table 8', 'Growth indicators of the ten topics')
table(['Topic', 'Share 2007–2021 (%)', 'Share 2022–2026 (%)', 'Change (pp)', 'Mean year', 'IRR per decade (95% CI)', 'p', 'Quadrant'], [
    ['T6 Digital research competence', '2.5', '12.9', '+10.3', '2023.3', '5.46 (1.10–27.04)', '.038', 'Emerging'],
    ['T4 Measuring research competence', '6.3', '16.8', '+10.5', '2022.9', '3.77 (1.18–12.01)', '.025', 'Established and growing'],
    ['T2 Action research competence', '6.3', '16.8', '+10.5', '2022.2', '2.41 (0.89–6.49)', '.083', 'Established and growing'],
    ['T3 Language teachers\\u2019 research engagement', '8.9', '17.8', '+9.0', '2022.1', '2.27 (0.91–5.65)', '.079', 'Established and growing'],
    ['T9 International publishing capacity', '2.5', '5.0', '+2.4', '2021.7', '1.85 (0.37–9.26)', '.455', 'Emerging (weak evidence)'],
    ['T10 Non-traditional HE research profiles', '5.1', '3.0', '−2.1', '2018.0', '0.53 (0.16–1.80)', '.307', 'Niche or declining'],
    ['T5 Practitioner research and supervision', '12.7', '9.9', '−2.8', '2021.2', '1.44 (0.60–3.49)', '.416', 'Established, declining share'],
    ['T8 Research-rich teaching profession', '15.2', '5.9', '−9.2', '2018.2', '0.56 (0.26–1.21)', '.140', 'Niche or declining'],
    ['T7 System-level capacity building', '15.2', '1.0', '−14.2', '2012.2', '0.09 (0.03–0.28)', '< .001', 'Niche or declining'],
    ['T1 Faculty mentoring and capacity building', '25.3', '10.9', '−14.4', '2017.5', '0.46 (0.26–0.82)', '.009', 'Established, declining share'],
], widths=[1.6, 0.65, 0.65, 0.6, 0.6, 1.1, 0.45, 1.05], size=8.5)
note('pp = percentage points. IRR = incidence rate ratio from a Poisson regression of the topic\\u2019s annual count on year, with log total annual output as offset; values above 1 indicate growth faster than the field. Quadrants are divided at the median prevalence and median change in share.')
figure(FK + 'Fig_k10_prevalence_growth.png', 'Figure 10', 'Prevalence and growth of the ten topics', width=5.8, notetext='Bubble size is proportional to the number of articles. T2 and T4 have the same prevalence and change in share and therefore overlap.')

H('3.7 Stability and robustness of the topic solution', 2)
para('Across ten new seeds, the ten-topic solution was reproduced with a mean ARI of 0.69 (range 0.54–0.81) and a mean normalised mutual information of 0.81; the refitted runs produced between seven and ten topics. Stability differed between topics (Table 6). Faculty mentoring (T1), action research competence (T2) and digital research competence (T6) were recovered in all ten runs, measurement of research competence (T4) and practitioner research and supervision (T5) in nine, and language teachers’ research engagement (T3) and non-traditional higher education (T10) in seven. International publishing capacity (T9) was recovered in five runs, and system-level capacity building (T7) and the research-rich teaching profession (T8) in only four, because these two teacher-education topics often merged into a single topic. Their separation should therefore be interpreted with caution. Agreement with other embedding models was low (ARI 0.32 with BGE and 0.36 with SPECTER2), so the exact topic boundaries depend on the embedding model.')
para('In the LDA robustness check, the ten BERTopic topics were nested within the four broader LDA topics: faculty capacity in higher education (mainly T1 and T9), action research and professional development (mainly T2, T5 and T3), measurement of research competence (mainly T4), and collaborative capacity building in teacher education (mainly T7, T8 and T1). Agreement at the document level was modest (ARI 0.13; NMI 0.25), as expected when ten topics are compared with four. Both models agreed that action research and the measurement of research competence were rising and that capacity building in teacher education was declining. Digital research competence was detected only by BERTopic.')

""")

# ---- discussion
rep("The topics with the highest share of international co-authorship, digital research competence and action research, are also among the rising topics",
    "The topics with the highest share of international co-authorship, digital research competence, language teachers\\u2019 research engagement and action research, are also among the rising topics")
rep("research from East and Southeast Asia on school teachers\\u2019 action research and on assessing their research competence (Abella et al., 2024; Prabandari et al., 2024).",
    "research from East and Southeast Asia on language teachers\\u2019 research engagement, school teachers\\u2019 action research and the assessment of research competence (Abella et al., 2024; Bai et al., 2014; Tarrayo et al., 2021).")
block("H('4.3 From building", "# ------------------------------------------------------------------ 5 implications",
"""H('4.3 From building capacity in systems to developing the competence of individual teachers', 2)
para('The ten-topic solution shows the shift in the field as a sequence of three stages. In the first stage (2007–2011), research on this topic was largely about building research capacity in systems and institutions: national programmes in teacher education (T7) and mentoring and support schemes for university faculty (T1) (Murray et al., 2009; Huenneke et al., 2017). In the second stage (2012–2021), attention moved to teacher educators themselves, as practitioner researchers and supervisors of student research (T5) and as members of a research-rich profession (T8) (Willemse et al., 2016; White et al., 2021). In the third stage (2022–2026), most studies concern the research competence of individual teachers: how it is developed through action research (T2) and research engagement (T3), how it is defined and measured (T4), and how it extends into the digital domain (T6).')
para('The finer resolution adds three observations to a coarser reading. First, the almost complete disappearance of system-level capacity building (T7, from 40% to 1%) indicates that the large, coordinated national programmes of the late 2000s have not been replaced by comparable initiatives in the literature. Second, the separate topic of language teachers’ research engagement (T3), concentrated in East and Southeast Asia, shows that much of the recent growth comes from teachers of English as a foreign language, for whom research literacy and scholarly writing are linked to professional identity and career progression (Bai et al., 2014; Tarrayo et al., 2021). Third, the higher-education literature is not homogeneous: alongside general faculty development (T1), it includes distinct concerns with international publishing in non-English-speaking systems (T9) and with the research role of lecturers in non-traditional institutions (T10) (Griffioen, 2020; Tran et al., 2020).')
H('4.4 Emerging and rising topics', 2)
para('For RQ5, the clearest emerging topic is digital research competence (T6): it is absent before 2017, has the most recent mean year and grew significantly faster than the field. The measurement of research competence (T4) is an established and rising topic. Action research (T2) and language teachers’ research engagement (T3) have gained share, but their growth estimates are less certain. International publishing capacity (T9) may be an emerging concern in non-English-speaking higher education systems, but the evidence is weak. These conclusions rest on small numbers of articles and wide confidence intervals, and they should be read as signals of where research attention is moving rather than as forecasts.')

""")

# ---- limitations: add stability caveat
rep("Topic boundaries depended on the embedding model, and the topic labels are provisional until reviewed.",
    "Topic boundaries depended on the embedding model; three of the ten topics (T7, T8 and T9) were recovered in only four or five of ten seed runs, so the fine-grained distinctions between them are tentative; and the topic labels are provisional until reviewed.")

# ---- future research tweak
rep("'**Under-represented contexts.**", "'**Language teachers and non-English-speaking systems.** Studies of how research literacy and scholarly writing are developed among language teachers and academic staff who publish in English as an additional language, including the effectiveness of writing and publication support.',\n    '**Under-represented contexts.**")
rep("dynamic topic models to trace the internal evolution of the large teacher-education topic.",
    "dynamic topic models to trace how the teacher-education topics (T5, T7 and T8) and the higher-education topics (T1, T9 and T10) evolve internally.")

# ---- conclusion
line("para('Over two decades, research on the development of research skills",
"para('Over two decades, research on the development of research skills among teachers and academic staff has grown rapidly, broadened from a few Anglophone countries to a wider set of Asian contributors, and moved through three stages: from building research capacity in systems and institutions, through the work of teacher educators as researchers and supervisors, to developing, measuring and digitally extending the competence of individual teachers. Collaboration has intensified but remains largely national. Digital research competence, the measurement of research competence, action research and the research engagement of language teachers are the topics on which future research and practice are most likely to build.')")

# ---- implications: international publishing support
rep("'**Research capacity policy at system level.**",
    "'**Support for publishing in non-English-speaking systems.** The topics on language teachers\\u2019 research engagement and international publishing capacity indicate that writing support, mentoring for publication and research literacy training remain central needs where academic staff publish in English as an additional language.',\n    '**Research capacity policy at system level.**")

# ---- references: add new studies
new_refs = [
    "    'Bai, L., Millwater, J., & Hudson, P. (2014). Chinese TEFL teachers\\u2019 perceptions about research and influences on their research endeavours. *Teacher Development, 18*(3), 349–368. https://doi.org/10.1080/13664530.2014.919344',\n",
    "    'Baumann, S. (2022). Research profile clusters among lecturers in non-traditional higher education: An exploratory analysis in the Swiss context. *International Journal of Educational Research Open, 3*, Article 100182. https://doi.org/10.1016/j.ijedro.2022.100182',\n",
    "    'Geerdink, G., Boei, F., Willemse, M., Kools, Q., & Van Vlokhoven, H. (2016). Fostering teacher educators\\u2019 professional development in research and in supervising student teachers\\u2019 research. *Teachers and Teaching: Theory and Practice, 22*(8), 965–982. https://doi.org/10.1080/13540602.2016.1200544',\n",
    "    'Griffioen, D. (2020). Building research capacity in new universities during times of academic drift: Lecturers professional profiles. *Higher Education Policy, 33*(2), 347–366. https://doi.org/10.1057/s41307-018-0091-y',\n",
    "    'Tanner, H., & Davies, S. M. B. (2009). How engagement with research changes the professional practice of teacher-educators: A case study from the Welsh Education Research Network. *Journal of Education for Teaching, 35*(4), 373–389. https://doi.org/10.1080/02607470903220448',\n",
    "    'Tarrayo, V. N., Hernandez, P. J. S., & Claustro, J. M. A. S. (2021). Research engagement by English language teachers in a Philippine university: Insights from a qualitative study. *Asia-Pacific Social Science Review, 21*(3), 74–85.',\n",
    "    'Tran, T., Trinh, T.-P.-T., Le, C.-M., Hoang, L.-K., & Pham, H.-H. (2020). Research as a base for sustainable development of universities: Using the Delphi method to explore factors affecting international publishing among Vietnamese academic staff. *Sustainability, 12*(8), Article 3449. https://doi.org/10.3390/su12083449',\n",
    "    'Ulla, M. B. (2018). Benefits and challenges of doing research: Experiences from Philippine public school teachers. *Issues in Educational Research, 28*(3), 797–810.',\n",
]
i = s.index("refs = [\n") + len("refs = [\n")
s = s[:i] + ''.join(new_refs) + s[i:]
# sort references alphabetically at build time
rep("for ref in refs:\n", "refs = sorted(refs, key=lambda r: r.lower())\nfor ref in refs:\n")

open('build_k10.py', 'w').write(s)
print('ok')
