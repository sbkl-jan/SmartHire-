import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.resumes.document_service import find_matches
from backend.resumes.taxonomy import SKILLS, SOFT_SKILLS


ALL_SKILLS = sorted(
    {skill for category in SKILLS.values() for skill in category} | set(SOFT_SKILLS),
    key=str.lower,
)


def extract_job_requirements(text):
    required = find_matches(text, ALL_SKILLS)
    sections = []
    for line in text.splitlines():
        normalized = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if normalized in {
            "requirements", "required skills", "responsibilities",
            "qualifications", "preferred", "experience", "education",
        }:
            sections.append(line.strip())
    return {
        "skills": required,
        "soft_skills": find_matches(text, SOFT_SKILLS),
        "sections": sorted(set(sections)),
    }


def calculate_match(resume_text, resume_structured, job_text, job_structured):
    resume_skills = set(resume_structured.get("skills", []))
    resume_soft_skills = set(resume_structured.get("soft_skills", []))
    required_skills = set(job_structured.get("skills", []))
    required_soft_skills = set(job_structured.get("soft_skills", []))

    technical_matched = sorted(resume_skills & required_skills, key=str.lower)
    soft_matched = sorted(resume_soft_skills & required_soft_skills, key=str.lower)
    matched = sorted(set(technical_matched) | set(soft_matched), key=str.lower)
    missing = sorted(
        (required_skills | required_soft_skills) - set(matched),
        key=str.lower,
    )

    required_count = len(required_skills | required_soft_skills)
    skill_coverage = len(matched) / required_count if required_count else 0.0

    if resume_text.strip() and job_text.strip():
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        matrix = vectorizer.fit_transform([resume_text, job_text])
        text_similarity = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    else:
        text_similarity = 0.0

    score = round((0.65 * skill_coverage + 0.35 * text_similarity) * 100)

    suggestions = []
    for skill in missing[:5]:
        suggestions.append(
            f"Build evidence of {skill} through a project, course, or quantified work example."
        )
    if text_similarity < 0.25:
        suggestions.append(
            "Use role-specific terminology from the job description in your professional summary and experience bullets."
        )
    if not resume_structured.get("education"):
        suggestions.append(
            "Add explicit education entries, including degree, institution, and graduation year where applicable."
        )
    if not resume_structured.get("experience"):
        suggestions.append(
            "Add work experience entries with measurable outcomes and technologies used."
        )

    return {
        "score": score,
        "matched_skills": matched,
        "missing_skills": missing,
        "technical_matches": technical_matched,
        "soft_skill_matches": soft_matched,
        "skill_coverage": round(skill_coverage * 100, 1),
        "text_similarity": round(text_similarity * 100, 1),
        "formula": "65% skill coverage + 35% TF-IDF cosine similarity",
        "suggestions": suggestions[:8],
    }
