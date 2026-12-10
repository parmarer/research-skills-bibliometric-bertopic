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

# ---- Author-reviewed labels (PKK, 10 December 2026). K1 and K4 revised; K0 (wording finalised), K2 and K3 kept as drafted. ----
AUTHOR = {
    0: "Research capacity building, mentoring and publishing of academic staff in higher education",
    1: "Action research and research engagement of school teachers and university lecturers",
    2: LABELS[2][0],
    3: LABELS[3][0],
    4: "Digital research competence of university lecturers and teachers",
}
SHORT.update({0: "Academic staff research capacity & publishing", 1: "Action research & engagement (teachers, lecturers)",
              4: "Digital research competence (lecturers, teachers)"})
