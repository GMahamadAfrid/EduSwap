
# ==========================================
# EDUSWAP - AI RECOMMENDATION ENGINE
# ==========================================

from .semantic_matcher import SemanticMatcher
from .vector_search import VectorSearch
from .feedback_storage import FeedbackStorage
from .config import MAX_RECOMMENDATIONS, MIN_MATCH_SCORE


class RecommendationEngine:

    def __init__(self):

        self.matcher = SemanticMatcher()
        self.vector_search = VectorSearch()
        self.feedback_storage = FeedbackStorage()

    # Calculate availability compatibility
    def availability_score(self, student1, student2):

        availability1 = str(
            student1.get("availability", "")
        ).strip().lower()

        availability2 = str(
            student2.get("availability", "")
        ).strip().lower()

        if not availability1 or not availability2:
            return 50.0

        if availability1 == availability2:
            return 100.0

        return 0.0

    # Calculate preference compatibility
    def preference_score(self, student1, student2):

        preference1 = student1.get("preferred_mode", "")
        preference2 = student2.get("preferred_mode", "")

        if not preference1 or not preference2:
            return 50.0

        if str(preference1).lower() == str(preference2).lower():
            return 100.0

        return 0.0

    # Generate student recommendations
    def generate_recommendations(
        self,
        target_student,
        students,
        limit=None
    ):

        if limit is None:
            limit = MAX_RECOMMENDATIONS

        if hasattr(target_student, "to_dict"):
            target_student = target_student.to_dict()

        if not isinstance(target_student, dict):
            raise ValueError("Invalid target student data.")

        if hasattr(students, "to_dict"):
            students = students.to_dict("records")

        if not isinstance(students, list):
            raise ValueError("Students must be a list.")

        if limit <= 0:
            return []

        target_id = target_student.get("student_id")

        learning_skills = target_student.get(
            "learn_skills", []
        )

        teaching_skills = target_student.get(
            "teach_skills", []
        )

        if isinstance(learning_skills, str):
            learning_skills = learning_skills.split(",")

        if isinstance(teaching_skills, str):
            teaching_skills = teaching_skills.split(",")

        self.vector_search.build_index(students)

        vector_results = self.vector_search.search_by_skills(
            learning_skills,
            limit=len(students)
        )

        vector_scores = {
            result["student_id"]: result["similarity_score"]
            for result in vector_results
        }

        recommendations = []

        for candidate in students:

            if hasattr(candidate, "to_dict"):
                candidate = candidate.to_dict()

            if candidate.get("student_id") == target_id:
                continue

            candidate_teach = candidate.get(
                "teach_skills", []
            )

            candidate_learn = candidate.get(
                "learn_skills", []
            )

            if isinstance(candidate_teach, str):
                candidate_teach = candidate_teach.split(",")

            if isinstance(candidate_learn, str):
                candidate_learn = candidate_learn.split(",")

            # Primary matching
            primary = self.matcher.match_skills(
                learning_skills,
                candidate_teach
            )

            # Reverse matching
            reverse = self.matcher.match_skills(
                candidate_learn,
                teaching_skills
            )

            availability = self.availability_score(
                target_student,
                candidate
            )

            preference = self.preference_score(
                target_student,
                candidate
            )

            vector_score = max(
                0.0,
                vector_scores.get(
                    candidate.get("student_id"), 0.0
                )
            ) * 100

            # Original compatibility score
            original_score = (
                primary["score"] * 0.40
                + reverse["score"] * 0.25
                + availability * 0.15
                + preference * 0.10
                + vector_score * 0.10
            )

            # Retrieve feedback from MySQL
            feedback = self.feedback_storage.get_feedback_score(
                candidate.get("student_id")
            )

            # Adjust score using student feedback
            if feedback["total_reviews"] > 0:

                final_score = (
                    original_score * 0.90
                    + feedback["feedback_score"] * 0.10
                )

            else:
                final_score = original_score

            if primary["total_matched"] == 0:
                continue

            if final_score < MIN_MATCH_SCORE:
                continue

            recommendations.append({

                "student_id": candidate.get("student_id"),

                "name": candidate.get("name", "Unknown"),

                "compatibility_score": round(
                    final_score, 2
                ),

                "primary_skill_score": primary["score"],

                "reverse_skill_score": reverse["score"],

                "availability_score": availability,

                "preference_score": preference,

                "semantic_score": round(vector_score, 2),

                "feedback_score": feedback["feedback_score"],

                "total_reviews": feedback["total_reviews"],

                "matched_skills": primary["matched_skills"],

                "unmatched_skills": primary["unmatched_skills"],

                "reverse_matches": reverse["matched_skills"]

            })

        recommendations.sort(
            key=lambda item: item["compatibility_score"],
            reverse=True
        )

        return recommendations[:limit]
