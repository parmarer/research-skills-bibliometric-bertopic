# LLM-drafted labels for the reduced five-topic solution (drafted by Claude from the top terms and the five most
# representative abstracts of each topic). To be reviewed and revised by the author (second reader).
LABELS = {
    0: ("Research capacity building, mentoring and publishing of academic staff in higher education",
        "Institutional programmes, mentoring, training and support for faculty research capacity, productivity and international publishing, including lecturers in non-traditional higher education."),
    1: ("Action research and research engagement of school and language teachers",
        "In-service teachers' action research competence, research engagement and literacy, with many studies of language teachers."),
    2: ("Conceptualising and measuring teachers' research competence",
        "Competence models, dimensions, questionnaires and scales for teachers' research competence and research literacy, with needs assessments."),
    3: ("Research capacity in teacher education and a research-rich teaching profession",
        "Teacher educators' practitioner research and supervision, system-level research capacity building in teacher education, and research-informed practice in the profession."),
    4: ("Digital research competence of university teachers",
        "Higher education teachers' use of ICT and digital resources in research, and technology-enhanced research skills training."),
}
SHORT = {0: "Faculty research capacity & publishing", 1: "Teachers' action research & engagement",
         2: "Measuring research competence", 3: "Teacher education research capacity", 4: "Digital research competence"}

# ---- Author-reviewed labels (PKK, 10 December 2026). Concise final labels chosen by the author; the longer
# descriptive labels approved earlier the same day are kept in AUTHOR_LONG for the results text. ----
AUTHOR_LONG = {
    0: "Research capacity building, mentoring and publishing of academic staff in higher education",
    1: "Action research and research engagement of school teachers and university lecturers",
    2: "Conceptualising and measuring teachers' research competence",
    3: "Research capacity in teacher education and a research-rich teaching profession",
    4: "Digital research competence of university lecturers and teachers",
}
AUTHOR = {
    0: "Academic staff research capacity building",
    1: "Action research and teacher research engagement",
    2: "Measuring teachers' research competence",
    3: "Research capacity in teacher education",
    4: "Digital research competence",
}
SHORT = dict(AUTHOR)   # concise labels are short enough for figures
