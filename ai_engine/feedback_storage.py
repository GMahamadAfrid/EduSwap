
from database import get_db_connection


class FeedbackStorage:

    def save_feedback(
        self, session_id, reviewer_id,
        reviewee_id, rating, comments=""
    ):

        rating = int(rating)

        if rating < 1 or rating > 5:
            raise ValueError("Rating must be between 1 and 5")

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO feedback
                (session_id, reviewer_id, reviewee_id, rating, comments)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (session_id, reviewer_id, reviewee_id, rating, comments)
            )

            connection.commit()
            return cursor.lastrowid

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()

    def get_feedback_score(self, student_id):

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                """
                SELECT COUNT(*), AVG(rating)
                FROM feedback
                WHERE reviewee_id = %s
                """,
                (student_id,)
            )

            total, average = cursor.fetchone()

            if total == 0:
                return {
                    "feedback_score": 50.0,
                    "total_reviews": 0,
                    "average_rating": 0.0
                }

            average = float(average)

            return {
                "feedback_score": round((average / 5) * 100, 2),
                "total_reviews": total,
                "average_rating": round(average, 2)
            }

        finally:
            cursor.close()
            connection.close()


    def get_feedback_history(self, student_id):

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                """
                SELECT
                    f.rating,
                    f.comments,
                    f.created_at,
                    s.name AS reviewer_name
                FROM feedback f
                JOIN students s
                    ON f.reviewer_id = s.student_id
                WHERE f.reviewee_id = %s
                ORDER BY f.created_at DESC
                """,
                (student_id,)
            )

            return cursor.fetchall()

        finally:
            cursor.close()
            connection.close()
