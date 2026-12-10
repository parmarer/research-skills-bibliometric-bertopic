# LLM-drafted labels for the 9-topic solution on 179 records (re-run 10 Dec 2026 after record 764 was excluded).
# Topics are matched to the 180-record 10-topic solution by document overlap; T0 merges former T6 and T7.
LABELS = {
    0: ("System-level research capacity building in teacher education and a research-rich teaching profession",
        "National and regional research capacity-building initiatives in teacher education, research cultures in schools of education and policy for a research-rich, research-informed teaching profession (merges former T6 and T7)."),
    1: ('Mentoring and institutional capacity building for faculty research productivity',
        "University programmes (mentoring, communities of practice, training courses, funding) that build academic staff's research capacity and output, often in health-professions education and resource-limited settings."),
    2: ('Teacher educators as practitioner researchers and research supervisors',
        'Practice-based and practitioner research, research literacy and supervision of student research by teacher educators.'),
    3: ("Conceptualising and measuring teachers' research competence",
        "Competence models, dimensions, questionnaires and scales for teachers' research competence and research literacy, with needs assessments."),
    4: ('Action research competence of school and language teachers',
        'Training, mentoring and support for in-service teachers and teacher educators to conduct action research in their own classrooms.'),
    5: ('Research engagement, literacy and scholarly writing of language teachers',
        "English and other language teachers' and teacher educators' research engagement, research literacy, agency, identity and writing for publication."),
    6: ('Digital research competence of university teachers',
        "Higher education teachers' use of ICT and digital resources in research, and technology-enhanced research skills training."),
    7: ('Research profiles of lecturers in non-traditional higher education',
        'Research self-efficacy, profiles and cultures of lecturers in universities of applied sciences, teacher education and other non-university institutions.'),
    8: ('International publishing capacity of academic staff',
        "Faculty members' skills, barriers and training for publishing in reputable international journals."),
}
SHORT = {0: 'System capacity & research-rich profession', 1: 'Faculty mentoring & capacity building', 2: 'Practitioner research & supervision', 3: 'Measuring research competence', 4: 'Action research competence', 5: "Language teachers' research engagement", 6: 'Digital research competence', 7: 'Non-traditional HE research profiles', 8: 'International publishing capacity'}
OLD_K10 = {0: [6, 7], 1: [0], 2: [4], 3: [3], 4: [1], 5: [2], 6: [5], 7: [9], 8: [8]}  # former 10-topic ids
