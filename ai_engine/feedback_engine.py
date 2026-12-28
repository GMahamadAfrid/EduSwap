
# ==========================================
# EDUSWAP - FEEDBACK LEARNING ENGINE
# ==========================================

from collections import defaultdict
from datetime import datetime


class FeedbackEngine:

    def __init__(self):

        self.feedback_records = []

        self.student_ratings = defaultdict(list)

    # Validate and record student feedback
    def record_feedback(
        self,
        student_id,
        mentor_id,
        rating,
        comments="",
        session_id=None
    ):

        if student_id == mentor_id:
            raise ValueError(
                "Students cannot rate themselves."
            )

        if not isinstance(rating, (int, float)):
            raise ValueError("Rating must be numeric.")

        if not 1 <= rating <= 5:
            raise ValueError(
                "Rating must be between 1 and 5."
            )

        feedback = {

            "student_id": student_id,

            "mentor_id": mentor_id,

            "session_id": session_id,

            "rating": float(rating),

            "comments": str(comments).strip(),

            "created_at": datetime.now().isoformat()

        }

        self.feedback_records.append(feedback)

        self.student_ratings[mentor_id].append(
            float(rating)
        )

        return feedback

    # Calculate average rating of a student
    def get_average_rating(self, student_id):

        ratings = self.student_ratings.get(
            student_id, []
        )

        if not ratings:
            return 0.0

        return round(
            sum(ratings) / len(ratings), 2
        )

    # Calculate feedback-based score
    def get_feedback_score(self, student_id):

        ratings = self.student_ratings.get(
            student_id, []
        )

        if not ratings:
            return {
                "feedback_score": 50.0,
                "total_reviews": 0,
                "average_rating": 0.0
            }

        average = sum(ratings) / len(ratings)

        score = (average / 5) * 100

        return {

            "feedback_score": round(score, 2),

            "total_reviews": len(ratings),

            "average_rating": round(average, 2)

        }

    # Adjust recommendation score using feedback
    def adjust_recommendation_score(
        self,
        original_score,
        student_id,
        feedback_weight=0.10
    ):

        if not 0 <= original_score <= 100:
            raise ValueError(
                "Original score must be between 0 and 100."
            )

        if not 0 <= feedback_weight <= 1:
            raise ValueError(
                "Feedback weight must be between 0 and 1."
            )

        feedback = self.get_feedback_score(student_id)

        feedback_score = feedback["feedback_score"]

        # Do not penalize new students with no reviews.
        if feedback["total_reviews"] == 0:

            return round(original_score, 2)

        adjusted_score = (
            original_score * (1 - feedback_weight)
            +
            feedback_score * feedback_weight
        )

        return round(adjusted_score, 2)

    # Get feedback history
    def get_feedback_history(self, student_id):

        return [
            feedback
            for feedback in self.feedback_records
            if feedback["mentor_id"] == student_id
        ]

    # Generate feedback summary
    def generate_feedback_summary(self, student_id):

        feedback = self.get_feedback_score(student_id)

        history = self.get_feedback_history(student_id)

        return {

            "student_id": student_id,

            "average_rating": feedback["average_rating"],

            "feedback_score": feedback["feedback_score"],

            "total_reviews": feedback["total_reviews"],

            "feedback_history": history

        }

    # Get feedback statistics
    def get_overall_statistics(self):

        total = len(self.feedback_records)

        if total == 0:

            return {
                "total_feedback": 0,
                "average_rating": 0.0,
                "five_star_reviews": 0
            }

        ratings = [
            item["rating"]
            for item in self.feedback_records
        ]

        return {

            "total_feedback": total,

            "average_rating": round(
                sum(ratings) / total, 2
            ),

            "five_star_reviews": sum(
                rating == 5 for rating in ratings
            )

        }
