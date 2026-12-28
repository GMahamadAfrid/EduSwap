from database import get_db_connection


class RecommendationStorage:

    def save_recommendations(self, student_id, recommendations):

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                "DELETE FROM recommendations WHERE student_id = %s",
                (student_id,)
            )

            for recommendation in recommendations:

                cursor.execute(
                    """
                    INSERT INTO recommendations
                    (student_id, recommended_student_id, compatibility_score)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        student_id,
                        recommendation["student_id"],
                        recommendation["compatibility_score"]
                    )
                )

            connection.commit()
            return True

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()