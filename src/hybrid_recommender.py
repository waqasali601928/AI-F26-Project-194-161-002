from skill_gap_analysis import analyze_skill_gap

LEVEL_RANK = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


class HybridCourseRecommender:
    def __init__(self, vector_store, enrollments_by_student: dict[str, set[str]] | None = None):
        self.vector_store = vector_store
        self.enrollments_by_student = enrollments_by_student or {}

    def _collab_overlap(self, student_id: str, course_id: str) -> float:
        my_courses = self.enrollments_by_student.get(student_id, set())
        if not my_courses or not self.enrollments_by_student:
            return 0.0
        peers = [c for sid, c in self.enrollments_by_student.items() if sid != student_id and (c & my_courses)]
        if not peers:
            return 0.0
        hits = sum(1 for c in peers if course_id in c)
        return round(hits / len(peers), 3)

    def recommend(self, student_id: str, user_profile: dict, interest_query: str, top_n: int = 3) -> list[dict]:
        candidates = self.vector_store.search(interest_query, top_k=max(top_n * 2, 6))
        target_level = LEVEL_RANK.get(user_profile.get("target_level", "Intermediate"), 2)
        completed = {c.strip().upper() for c in (user_profile.get("completed_courses", "")).split(",") if c.strip()}

        ranked = []
        for c in candidates:
            if str(c["course_id"]).upper() in completed:
                continue
            gap = analyze_skill_gap(user_profile, c)
            level_diff = abs(LEVEL_RANK.get(c.get("level", "Intermediate"), 2) - target_level)
            level_score = max(0.0, 1.0 - 0.35 * level_diff)
            collab_score = self._collab_overlap(student_id, str(c["course_id"]))

            final_score = round(
                0.50 * c["semantic_score"]
                + 0.30 * gap["readiness_score"]
                + 0.10 * level_score
                + 0.10 * collab_score,
                3,
            )
            ranked.append({**c, **gap, "collab_score": collab_score, "final_score": final_score})

        ranked.sort(key=lambda x: x["final_score"], reverse=True)
        return ranked[:top_n]