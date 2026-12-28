
# ==========================================
# EDUSWAP - DATA ANALYTICS ENGINE
# ==========================================

from collections import Counter
from statistics import mean
from database import get_db_connection, get_all_students_for_ai


class AnalyticsEngine:

    def __init__(self):

        self.student_data = []
        self.recommendation_data = []
        self.feedback_data = []

    # Load all analytics data directly from MySQL
    def load_data_from_database(self):

        # Load student information
        students = get_all_students_for_ai()
        self.load_student_data(students)

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:

            # Load recommendation information
            cursor.execute("""
                SELECT
                    student_id,
                    recommended_student_id,
                    compatibility_score,
                    generated_at
                FROM recommendations
            """)

            recommendations = cursor.fetchall()

            # Load feedback information
            cursor.execute("""
                SELECT
                    feedback_id,
                    session_id,
                    reviewer_id,
                    reviewee_id,
                    rating,
                    comments,
                    created_at
                FROM feedback
            """)

            feedback = cursor.fetchall()

            self.load_recommendation_data(recommendations)
            self.load_feedback_data(feedback)

            return {
                "students_loaded": len(self.student_data),
                "recommendations_loaded": len(self.recommendation_data),
                "feedback_loaded": len(self.feedback_data)
            }

        finally:
            cursor.close()
            connection.close()

    # Load student information
    def load_student_data(self, students):

        if students is None:
            self.student_data = []
            return 0

        if hasattr(students, "to_dict"):
            students = students.to_dict("records")

        if not isinstance(students, list):
            raise ValueError("Student data must be a list or DataFrame.")

        self.student_data = [
            student for student in students
            if isinstance(student, dict)
        ]

        return len(self.student_data)

    # Load recommendation information
    def load_recommendation_data(self, recommendations):

        if recommendations is None:
            self.recommendation_data = []
            return 0

        if not isinstance(recommendations, list):
            raise ValueError("Recommendations must be a list.")

        self.recommendation_data = [
            item for item in recommendations
            if isinstance(item, dict)
        ]

        return len(self.recommendation_data)

    # Load feedback information
    def load_feedback_data(self, feedback):

        if feedback is None:
            self.feedback_data = []
            return 0

        if not isinstance(feedback, list):
            raise ValueError("Feedback must be a list.")

        self.feedback_data = [
            item for item in feedback
            if isinstance(item, dict)
        ]

        return len(self.feedback_data)

    # Convert skill fields into a clean list
    def _get_skills(self, student, field):

        skills = student.get(field, [])

        if isinstance(skills, str):
            skills = skills.split(",")

        if not isinstance(skills, (list, tuple, set)):
            return []

        return [
            str(skill).strip().title()
            for skill in skills
            if skill and str(skill).strip()
        ]

    # Find most popular teaching skills
    def get_popular_teaching_skills(self, limit=10):

        skill_counter = Counter()

        for student in self.student_data:
            skills = self._get_skills(student, "teach_skills")
            skill_counter.update(skills)

        return [
            {"skill": skill, "count": count}
            for skill, count in skill_counter.most_common(max(0, limit))
        ]

    # Find most requested learning skills
    def get_popular_learning_skills(self, limit=10):

        skill_counter = Counter()

        for student in self.student_data:
            skills = self._get_skills(student, "learn_skills")
            skill_counter.update(skills)

        return [
            {"skill": skill, "count": count}
            for skill, count in skill_counter.most_common(max(0, limit))
        ]

    # Calculate student activity statistics
    def get_student_statistics(self):

        total_students = len(self.student_data)

        active_teachers = sum(
            bool(self._get_skills(student, "teach_skills"))
            for student in self.student_data
        )

        active_learners = sum(
            bool(self._get_skills(student, "learn_skills"))
            for student in self.student_data
        )

        return {
            "total_students": total_students,
            "active_teachers": active_teachers,
            "active_learners": active_learners,
            "students_both_teaching_and_learning": sum(
                bool(self._get_skills(student, "teach_skills"))
                and bool(self._get_skills(student, "learn_skills"))
                for student in self.student_data
            )
        }

    # Validate numeric score
    def _valid_score(self, value):

        try:
            score = float(value)
            return 0 <= score <= 100

        except (TypeError, ValueError):
            return False

    # Analyse recommendation performance
    def get_recommendation_statistics(self):

        scores = [
            float(item["compatibility_score"])
            for item in self.recommendation_data
            if self._valid_score(item.get("compatibility_score"))
        ]

        if not scores:
            return {
                "total_recommendations": len(self.recommendation_data),
                "average_compatibility": 0.0,
                "highest_compatibility": 0.0
            }

        return {
            "total_recommendations": len(self.recommendation_data),
            "average_compatibility": round(mean(scores), 2),
            "highest_compatibility": round(max(scores), 2)
        }

    # Analyse student feedback
    def get_feedback_statistics(self):

        ratings = []

        for item in self.feedback_data:

            try:
                rating = float(item.get("rating"))

                if 1 <= rating <= 5:
                    ratings.append(rating)

            except (TypeError, ValueError):
                continue

        if not ratings:
            return {
                "total_feedback": len(self.feedback_data),
                "average_rating": 0.0,
                "five_star_reviews": 0
            }

        return {
            "total_feedback": len(self.feedback_data),
            "average_rating": round(mean(ratings), 2),
            "five_star_reviews": sum(
                rating == 5 for rating in ratings
            )
        }

    # Generate complete platform analytics
    def generate_platform_report(self):

        return {
            "student_statistics": self.get_student_statistics(),
            "popular_teaching_skills": self.get_popular_teaching_skills(),
            "popular_learning_skills": self.get_popular_learning_skills(),
            "recommendation_statistics": self.get_recommendation_statistics(),
            "feedback_statistics": self.get_feedback_statistics()
        }

    # Prepare analytics data for Power BI
    def get_power_bi_data(self):

        return {
            "student_statistics": [
                self.get_student_statistics()
            ],
            "teaching_skills": self.get_popular_teaching_skills(),
            "learning_skills": self.get_popular_learning_skills(),
            "recommendations": self.recommendation_data,
            "feedback": self.feedback_data
        }
