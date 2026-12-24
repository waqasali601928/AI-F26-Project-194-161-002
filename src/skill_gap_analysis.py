def _tokenize(text: str) -> set[str]:
    return {t.strip().lower() for t in (text or "").replace(",", " ").split() if t.strip()}


def analyze_skill_gap(user_profile: dict, course: dict) -> dict:
    current_skills = _tokenize(user_profile.get("current_skills", ""))
    completed = _tokenize(user_profile.get("completed_courses", ""))

    required_skills = _tokenize(course.get("skills_required", ""))
    prereqs = _tokenize(course.get("prereq_codes", ""))

    missing_skills = sorted(required_skills - current_skills)
    missing_prereqs = sorted(prereqs - completed)

    denom = max(1, len(required_skills) + len(prereqs))
    met = (len(required_skills) - len(missing_skills)) + (len(prereqs) - len(missing_prereqs))
    readiness = round(met / denom, 3)

    return {
        "missing_skills": missing_skills,
        "missing_prereqs": missing_prereqs,
        "readiness_score": readiness,
        "eligible_to_register": len(missing_prereqs) == 0,
    }